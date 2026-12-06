#!/usr/bin/env python3
"""Cross-platform local WebSocket bridge for Valet Bridge MCP servers."""

import asyncio
import contextlib
from dataclasses import dataclass
import json
import logging
from logging.handlers import RotatingFileHandler
import math
import os
import re
import signal
import socket
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    import websockets
except ImportError:
    websockets = None


if getattr(sys, "frozen", False):
    # PyInstaller build: config.json and logs live next to the .exe, not in the temp extraction dir.
    ROOT = Path(sys.executable).resolve().parent
else:
    ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "config.json"
LOG_PATH = ROOT / "logs" / "bridge_debug.log"
LOG_MAX_BYTES = 5 * 1024 * 1024
LOG_BACKUP_COUNT = 3
HOSTS = ["127.0.0.1", "::1"]
STREAM_HOST = "127.0.0.1"
STREAM_BACKLOG = 200
MAX_STREAM_BACKLOG_BYTES = 8 * 1024 * 1024
MAX_STREAM_SUBSCRIBER_BYTES = 2 * 1024 * 1024
MAX_STREAM_FRAME_BYTES = 256 * 1024
PROGRESS_RATE_CAPACITY = 60
PROGRESS_RATE_PER_SECOND = 1.0
MONITOR_BROADCAST_TIMEOUT = 5
STREAM_CLEANUP_TIMEOUT = 2
MCP_WRITE_TIMEOUT = 30
ALLOWED_STREAM_EVENTS = frozenset({
    "tool_start", "tool_end", "tool_loading", "stream", "progress", "stall",
})

# Internal defaults used when the matching environment variable is absent. The
# extension ID mirrors start.bat, so a tray-launched valet.exe with no environment
# still only accepts this extension (an empty allowlist would accept any origin).
DEFAULT_PORT = 18613
DEFAULT_EXTENSION_ID = "enoacjlndkeagflmgjleklneignleceh"

# WebSocket origin policy. A browser always sends an Origin header on the handshake, so
# without a check any page the user has open could connect to ws://127.0.0.1:PORT and
# run MCP tools, including run_command and write_file through the VS Code server. Only
# extension origins are accepted. Requests without an Origin (CLI clients, tests,
# native apps) are allowed because they are not cross-site browser requests.
EXTENSION_ORIGIN_SCHEMES = ("chrome-extension", "moz-extension", "safari-web-extension")

# Lifecycle hook: the tray installs a callback here to learn the PID of every MCP
# child the bridge spawns, so it can place the child in a kill-on-close Job Object
# and keep a registry for a bounded shutdown fallback. Called with the child PID
# right after spawn; a plain run (no tray) leaves it empty. Exceptions from the
# hook are swallowed so a lifecycle problem can never fail a tool call path.
_child_spawn_hooks = []


def add_child_spawn_hook(callback):
    """Register a callback(pid) invoked for every spawned MCP child process."""
    if callback is not None and callback not in _child_spawn_hooks:
        _child_spawn_hooks.append(callback)


def _notify_child_spawn(pid):
    for callback in list(_child_spawn_hooks):
        try:
            callback(pid)
        except Exception as error:  # noqa: BLE001 - never break spawning
            log(f"child spawn hook failed: {type(error).__name__}: {error}")


@dataclass(frozen=True)
class Settings:
    port: int
    stream_port: int
    allowed_extension_ids: frozenset
    extra_origins: tuple


def load_settings() -> "Settings":
    """Read bridge settings from the environment, applying internal defaults.

    Called at import (to seed the CLI constants) and again by run()/the tray so a
    launcher can supply its own ports and allowlist without editing the
    environment. An environment variable always wins over the default.
    """
    port = int(os.environ.get("ZS_BRIDGE_PORT", str(DEFAULT_PORT)))
    stream_port = int(os.environ.get("ZS_BRIDGE_STREAM_PORT", str(port + 1)))
    allowed = frozenset(
        extension_id.strip().lower()
        for extension_id in os.environ.get(
            "ZS_BRIDGE_ALLOWED_EXTENSION_IDS", DEFAULT_EXTENSION_ID
        ).split(",")
        if extension_id.strip()
    )
    extra = tuple(
        origin.strip().lower()
        for origin in os.environ.get("ZS_BRIDGE_EXTRA_ORIGINS", "").split(",")
        if origin.strip()
    )
    return Settings(
        port=port,
        stream_port=stream_port,
        allowed_extension_ids=allowed,
        extra_origins=extra,
    )


def apply_settings(settings: "Settings") -> None:
    """Publish settings to the module constants the origin policy reads.

    _origin_allowed keeps reading module-level ALLOWED_EXTENSION_IDS/EXTRA_ORIGINS
    so callers and tests that patch those names keep working; a launcher (the tray)
    calls this once at startup to install its own values before run().
    """
    global PORT, STREAM_PORT, ALLOWED_EXTENSION_IDS, EXTRA_ORIGINS
    PORT = settings.port
    STREAM_PORT = settings.stream_port
    ALLOWED_EXTENSION_IDS = settings.allowed_extension_ids
    EXTRA_ORIGINS = settings.extra_origins


_initial_settings = load_settings()
PORT = _initial_settings.port
STREAM_PORT = _initial_settings.stream_port
ALLOWED_EXTENSION_IDS = _initial_settings.allowed_extension_ids
EXTRA_ORIGINS = _initial_settings.extra_origins


def _origin_allowed(origin: Optional[str]) -> bool:
    if origin is None:
        return True
    candidate = origin.strip().lower()
    if not candidate:
        return True
    scheme, separator, rest = candidate.partition("://")
    if not separator or not rest:
        return False
    if candidate in EXTRA_ORIGINS:
        return True
    if scheme == "chrome-extension":
        extension_id, path_separator, _ = rest.partition("/")
        if path_separator or not extension_id:
            return False
        return not ALLOWED_EXTENSION_IDS or extension_id in ALLOWED_EXTENSION_IDS
    if ALLOWED_EXTENSION_IDS and scheme in EXTENSION_ORIGIN_SCHEMES:
        return False
    return scheme in EXTENSION_ORIGIN_SCHEMES


def _websocket_origin(websocket: Any) -> Optional[str]:
    request = getattr(websocket, "request", None)
    headers = getattr(request, "headers", None)
    if headers is None:
        return None
    try:
        return headers.get("Origin")
    except Exception:
        return None


def _build_origin_gate() -> Optional[Any]:
    """Reject foreign origins during the handshake, across websockets API versions.

    websockets >= 14 serves with ``process_request(connection, request)`` and expects a
    Response from ``connection.respond()``; older releases call ``process_request(path,
    request_headers)`` and expect a ``(status, headers, body)`` tuple.
    """
    if websockets is None:
        return None
    serve = getattr(websockets, "serve", None)
    modern = str(getattr(serve, "__module__", "")).startswith("websockets.asyncio")

    if modern:
        async def process_request(connection: Any, request: Any) -> Any:
            origin = request.headers.get("Origin")
            if _origin_allowed(origin):
                return None
            log(f"rejected websocket origin={origin!r}")
            return connection.respond(403, "Origin not allowed.\n")
        return process_request

    async def process_request_legacy(path: Any, request_headers: Any) -> Any:
        origin = request_headers.get("Origin")
        if _origin_allowed(origin):
            return None
        log(f"rejected websocket origin={origin!r}")
        return (403, [], b"Origin not allowed.\n")
    return process_request_legacy


# Self-contained live view served at "/" on the stream port. Kept as one small
# string so the bridge still has no template/build dependency: it renders the
# SAME frames /events already streams (event, tool, ms, chars/tok) plus a
# /status poll for the "running now" elapsed time.
INDEX_HTML = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>Valet bridge · live</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
 :root{color-scheme:dark}
 body{margin:0;background:#0d0f12;color:#e6e6ea;font:13px/1.45 ui-sans-serif,"Segoe UI",sans-serif}
 header{display:flex;align-items:center;gap:12px;padding:14px 18px;border-bottom:1px solid #23262d;position:sticky;top:0;background:#0d0f12}
 h1{font-size:14px;margin:0;font-weight:700;letter-spacing:.2px}
 .dot{width:8px;height:8px;border-radius:50%;background:#5cbf9a;box-shadow:0 0 8px #5cbf9a}
 .dot.busy{background:#eab308;box-shadow:0 0 8px #eab308}
 .muted{color:#8a8f9a}
 .mono{font-variant-numeric:tabular-nums;font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
 #now{padding:12px 18px;border-bottom:1px solid #23262d}
 #now .row{display:flex;justify-content:space-between;gap:12px;padding:3px 0}
 table{width:100%;border-collapse:collapse}
 th,td{text-align:left;padding:6px 18px;border-bottom:1px solid #171a1f;white-space:nowrap}
 th{color:#8a8f9a;font-weight:600;font-size:11px;text-transform:uppercase;letter-spacing:.6px}
 tr.start td:nth-child(2){color:#fde68a}
 tr.end td:nth-child(2){color:#5cbf9a}
 tr.end.bad td:nth-child(2){color:#ef6b6b}
 td.cmd{max-width:46vw;overflow:hidden;text-overflow:ellipsis}
</style></head><body>
<header><span class="dot" id="dot"></span><h1>Valet bridge</h1>
 <span class="muted mono" id="meta">connecting…</span></header>
<div id="now"><div class="row muted"><span>running now</span><span class="mono" id="queue">0</span></div><div id="busy"></div></div>
<table><thead><tr><th>time</th><th>event</th><th>tool</th><th>ms</th><th>tok</th><th>detail</th></tr></thead>
<tbody id="rows"></tbody></table>
<script>
const rows=document.getElementById('rows'), dot=document.getElementById('dot'),
      meta=document.getElementById('meta'), busy=document.getElementById('busy'),
      queue=document.getElementById('queue');
const esc=(s)=>String(s==null?'':s).replace(/[&<>"]/g,(c)=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function add(f){
  const tr=document.createElement('tr');
  const bad=f.ok===false||f.error;
  tr.className=(f.event==='tool_start'?'start':f.event==='tool_end'?'end':'')+(bad?' bad':'');
  const t=new Date((f.at||Date.now()/1000)*1000).toLocaleTimeString();
  const detail=f.error||f.detail||f.phase||f.server||(f.chars!=null?f.chars+' chars':'');
  tr.innerHTML='<td class="mono muted">'+t+'</td><td>'+esc(f.event)+'</td><td class="cmd">'+esc(f.tool||'')+
    '</td><td class="mono">'+(f.ms!=null?esc(f.ms):'')+'</td><td class="mono">'+(f.tok!=null?esc(f.tok):'')+
    '</td><td class="cmd muted">'+esc(detail)+'</td>';
  rows.prepend(tr);
  while(rows.children.length>200) rows.lastChild.remove();
}
async function poll(){
  try{
    const s=await (await fetch('/status',{cache:'no-store'})).json();
    meta.textContent='v'+(s.version||'?')+' · seq '+s.seq+' · '+s.subscribers+' subscriber(s)';
    queue.textContent=s.queue;
    dot.className='dot'+(s.queue?' busy':'');
    busy.innerHTML=(s.busy||[]).map(b=>'<div class="row"><span>'+esc(b.tool||'?')+
      '</span><span class="mono">'+(((b.elapsed_ms||0)/1000).toFixed(1))+'s</span></div>').join('')
      ||'<div class="row muted"><span>idle</span><span></span></div>';
  }catch(e){ meta.textContent='bridge unreachable'; dot.className='dot busy'; }
}
const es=new EventSource('/events');
es.onmessage=()=>{};
['tool_start','tool_end','tool_loading','stream','stall'].forEach(n=>es.addEventListener(n,e=>{
  try{ add(Object.assign({event:n},JSON.parse(e.data))); }catch(_){}
}));
poll(); setInterval(poll,1000);
</script></body></html>"""
MCP_PROTOCOL_VERSION = "2024-11-05"
BRIDGE_VERSION = "3.9.14"
MAX_LOG_CHARS = 1000
MAX_CONCURRENT_REQUESTS = 32
MAX_PENDING_REQUESTS_PER_CLIENT = 128
BIG_PAYLOAD_THREAD_BYTES = 256 * 1024
MCP_MAX_MESSAGE_BYTES = 128 * 1024 * 1024
MAX_MCP_TOOL_TIMEOUT_SECONDS = 300.0
# Gives a capped MCP child time to return its timeout error before the bridge deadline.
MCP_TOOL_TIMEOUT_MARGIN_SECONDS = 10.0
# Transport-level replay guard. Two live extension instances can share this bridge
# (the daily Chrome and the CDP test Chrome both load the same unpacked folder), and
# a stale instance keeps re-sending one identical call - measured: the same
# `list_dir` every 30-40 s for over an hour because that process still runs the old
# bundle in memory. Re-running it cannot yield new information, so an identical call
# that arrives AGAIN right after itself is answered from the previous result,
# but only when the server explicitly marks the tool read-only.
# Deliberately narrow: only a consecutive repeat (list_dir -> write_file -> list_dir
# is never suppressed) and only within this window.
DUPLICATE_CALL_TTL = 300.0

# A caller that sends no turn id cannot be answered from the long cache: a repeat
# may be deliberate new work, and only the caller knows. But a byte-identical call
# that arrives seconds apart is a re-render replay, not a new request: the page
# re-dispatches the same DOM chip, and an extension that predates the turn threading
# (or the workspace probe, which never carries a turn) re-sends the identical call
# over and over. Running that again multiplies turns in a long chat and is one of
# the ways such a chat hits provider rate limits, so a turnless repeat is answered
# from the previous result - but only for explicitly read-only tools and inside
# this short window. After it, the call is real work again, which keeps an
# intentional repeat honest.
TURNLESS_REPLAY_TTL = 5.0

def _configure_logging(log_path: Path) -> RotatingFileHandler:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(
        str(log_path),
        maxBytes=LOG_MAX_BYTES,
        backupCount=LOG_BACKUP_COUNT,
        encoding="utf-8",
    )
    handler.setFormatter(logging.Formatter(
        "%(asctime)s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    ))
    logger = logging.getLogger()
    logger.addHandler(handler)
    if logger.level == logging.NOTSET or logger.level > logging.INFO:
        logger.setLevel(logging.INFO)
    return handler


_LOG_HANDLER = _configure_logging(LOG_PATH)


def log(message: str) -> None:
    logging.info(message)
    # A PyInstaller --noconsole build has sys.stdout set to None; printing would raise.
    stream = getattr(sys, "stdout", None)
    if stream is not None:
        try:
            print(message, flush=True)
        except (OSError, ValueError):
            pass


def _json_line(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


class MCPServer:
    def __init__(self, server_id: str, config: Dict[str, Any]) -> None:
        self.server_id = server_id
        self.config = config
        self.process: Optional[asyncio.subprocess.Process] = None
        self.tools: List[Dict[str, Any]] = []
        self._next_id = 1
        self._pending: Dict[int, asyncio.Future] = {}
        self._write_lock = asyncio.Lock()
        self._reader_task: Optional[asyncio.Task] = None
        self._stderr_task: Optional[asyncio.Task] = None
        self._start_lock = asyncio.Lock()
        self.error: Optional[str] = None
        self._stderr_failed = False
        self.ready = False

    @property
    def alive(self) -> bool:
        reader_dead = bool(self._reader_task and self._reader_task.done())
        return bool(
            self.process
            and self.process.returncode is None
            and not reader_dead
            and not self._stderr_failed
        )

    async def start(self) -> bool:
        async with self._start_lock:
            if self.alive and self.ready:
                return True
            await self._stop_unlocked()
            command = self.config.get("command")
            args = self.config.get("args", [])
            if not isinstance(command, str) or not command.strip():
                self.error = "MCP server command is missing."
                log(f"[{self.server_id}] {self.error}")
                return False
            if not isinstance(args, list) or not all(isinstance(arg, str) for arg in args):
                self.error = "MCP server args must be an array of strings."
                log(f"[{self.server_id}] {self.error}")
                return False

            env = os.environ.copy()
            server_env = self.config.get("env", {})
            if not isinstance(server_env, dict):
                self.error = "MCP server env must be an object."
                log(f"[{self.server_id}] {self.error}")
                return False
            env.update({str(key): str(value) for key, value in server_env.items()})
            # Windowless tray build: never flash a console window for MCP children.
            spawn_kwargs = {}
            if sys.platform == "win32":
                spawn_kwargs["creationflags"] = 0x08000000  # CREATE_NO_WINDOW
            try:
                self.process = await asyncio.create_subprocess_exec(
                    command,
                    *args,
                    cwd=str(ROOT),
                    env=env,
                    stdin=asyncio.subprocess.PIPE,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    limit=MCP_MAX_MESSAGE_BYTES,
                    **spawn_kwargs,
                )
            except (OSError, ValueError) as error:
                self.error = str(error)
                log(f"[{self.server_id}] failed to launch: {self.error}")
                return False

            # Lifecycle: tell the tray the child PID (Job Object assignment + registry).
            try:
                child_pid = self.process.pid
                if child_pid:
                    _notify_child_spawn(child_pid)
            except Exception:
                pass

            self.tools = []
            self.error = None
            self._stderr_failed = False
            self._reader_task = asyncio.create_task(self._read_stdout())
            self._stderr_task = asyncio.create_task(self._read_stderr())
            try:
                await self._request(
                    "initialize",
                    {
                        "protocolVersion": MCP_PROTOCOL_VERSION,
                        "capabilities": {},
                        "clientInfo": {"name": "gemini-connector-bridge", "version": BRIDGE_VERSION},
                    },
                    timeout=12,
                )
                await self._notify("notifications/initialized")
                result = await self._request("tools/list", {}, timeout=20)
                raw_tools = result.get("tools", []) if isinstance(result, dict) else []
                if not isinstance(raw_tools, list):
                    raise RuntimeError("MCP tools/list returned an invalid tool list.")
                if self._stderr_failed:
                    raise RuntimeError(self.error or "MCP stderr reader failed.")
                self.tools = [
                    tool for tool in raw_tools
                    if isinstance(tool, dict) and isinstance(tool.get("name"), str)
                ]
                self.ready = True
                log(f"[{self.server_id}] MCP server up ({len(self.tools)} tools advertised)")
                return True
            except asyncio.CancelledError:
                await self._stop_unlocked()
                raise
            except Exception as error:
                self.error = str(error)
                log(f"[{self.server_id}] MCP startup failed: {self.error}")
                await self._stop_unlocked()
                return False

    async def stop(self) -> None:
        async with self._start_lock:
            await self._stop_unlocked()

    async def _stop_unlocked(self) -> None:
        process = self.process
        self.process = None
        self.tools = []
        self.ready = False
        for task in (self._reader_task, self._stderr_task):
            if task and not task.done():
                task.cancel()
        tasks = [task for task in (self._reader_task, self._stderr_task) if task]
        self._reader_task = None
        self._stderr_task = None
        for future in self._pending.values():
            if not future.done():
                future.set_exception(RuntimeError(f"{self.server_id} MCP server stopped."))
        self._pending.clear()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        if not process or process.returncode is not None:
            return
        if process.stdin:
            try:
                process.stdin.close()
            except (BrokenPipeError, OSError):
                pass
        try:
            await asyncio.wait_for(process.wait(), timeout=2)
        except asyncio.TimeoutError:
            process.terminate()
            try:
                await asyncio.wait_for(process.wait(), timeout=2)
            except asyncio.TimeoutError:
                process.kill()
                await process.wait()

    async def _send(self, payload: Dict[str, Any]) -> None:
        process = self.process
        if not process or process.returncode is not None or not process.stdin:
            raise RuntimeError(f"{self.server_id} MCP server is offline.")
        data = (_json_line(payload) + "\n").encode("utf-8")
        async with self._write_lock:
            process.stdin.write(data)
            await asyncio.wait_for(process.stdin.drain(), timeout=MCP_WRITE_TIMEOUT)

    async def _request(
        self, method: str, params: Dict[str, Any], timeout: float = 30
    ) -> Any:
        request_id = self._next_id
        self._next_id += 1
        future = asyncio.get_running_loop().create_future()
        self._pending[request_id] = future
        try:
            await self._send(
                {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "method": method,
                    "params": params,
                }
            )
            response = await asyncio.wait_for(future, timeout=timeout)
        except asyncio.TimeoutError:
            await self._cancel_pending_request(request_id, "Request timed out.")
            raise
        except asyncio.CancelledError:
            try:
                await self._cancel_pending_request(request_id, "Request cancelled.")
            except asyncio.CancelledError:
                pass
            raise
        finally:
            self._pending.pop(request_id, None)
        if "error" in response:
            detail = response["error"]
            if isinstance(detail, dict):
                raise RuntimeError(str(detail.get("message") or detail))
            raise RuntimeError(str(detail))
        return response.get("result")

    async def _cancel_pending_request(self, request_id: int, reason: str) -> None:
        notification = asyncio.create_task(
            self._notify(
                "notifications/cancelled",
                {"requestId": request_id, "reason": reason},
            )
        )
        try:
            await asyncio.wait_for(asyncio.shield(notification), timeout=1)
        except asyncio.CancelledError:
            notification.cancel()
            raise
        except Exception as error:
            log(f"[{self.server_id}] MCP cancellation notification failed: {error}")

    async def _notify(self, method: str, params: Optional[Dict[str, Any]] = None) -> None:
        await self._send(
            {
                "jsonrpc": "2.0",
                "method": method,
                "params": params or {},
            }
        )

    async def call_tool(
        self, tool_name: str, arguments: Dict[str, Any], timeout: float
    ) -> Dict[str, Any]:
        if not self.alive:
            raise RuntimeError(f"{self.server_id} MCP server is offline.")
        result = await self._request(
            "tools/call",
            {"name": tool_name, "arguments": arguments},
            timeout=timeout,
        )
        if not isinstance(result, dict):
            text = result if isinstance(result, str) else json.dumps(result, ensure_ascii=False)
            return {"content": [{"type": "text", "text": text}]}
        content = result.get("content")
        if not isinstance(content, list):
            raise RuntimeError("MCP tools/call returned invalid content; expected an array.")
        if any(not isinstance(item, dict) for item in content):
            raise RuntimeError("MCP tools/call returned an invalid content block.")
        return result

    async def _read_stdout(self) -> None:
        process = self.process
        if not process or not process.stdout:
            return
        buffer = bytearray()
        discarding_oversized_message = False
        try:
            while True:
                chunk = await process.stdout.read(64 * 1024)
                if not chunk:
                    if buffer and not discarding_oversized_message:
                        await self._handle_stdout_line(bytes(buffer))
                    break
                buffer.extend(chunk)
                while True:
                    newline = buffer.find(b"\n")
                    if discarding_oversized_message:
                        if newline < 0:
                            buffer.clear()
                            break
                        del buffer[:newline + 1]
                        discarding_oversized_message = False
                        continue
                    if newline >= 0:
                        if newline + 1 > MCP_MAX_MESSAGE_BYTES:
                            del buffer[:newline + 1]
                            self._fail_oversized_response()
                            continue
                        line = bytes(buffer[:newline + 1])
                        del buffer[:newline + 1]
                        await self._handle_stdout_line(line)
                        continue
                    if len(buffer) > MCP_MAX_MESSAGE_BYTES:
                        buffer.clear()
                        discarding_oversized_message = True
                        self._fail_oversized_response()
                    break
        except asyncio.CancelledError:
            raise
        except Exception as error:
            log(f"[{self.server_id}] MCP stdout read failed: {type(error).__name__}: {error}")
        finally:
            if self.process is process:
                log(f"[{self.server_id}] MCP stdout closed.")
                for future in self._pending.values():
                    if not future.done():
                        future.set_exception(RuntimeError(f"{self.server_id} MCP server disconnected."))

    def _fail_oversized_response(self) -> None:
        waiting = [
            (request_id, future)
            for request_id, future in self._pending.items()
            if not future.done()
        ]
        log(
            f"[{self.server_id}] MCP response exceeded "
            f"{MCP_MAX_MESSAGE_BYTES} bytes; discarding it."
        )
        if len(waiting) == 1:
            request_id, future = waiting[0]
            future.set_exception(
                RuntimeError(
                    f"{self.server_id} MCP response for request {request_id} was too large "
                    f"(over {MCP_MAX_MESSAGE_BYTES} bytes). Request a smaller range or fewer items."
                )
            )
        elif len(waiting) > 1:
            log(
                f"[{self.server_id}] oversized response ID is unavailable with multiple "
                "requests pending; leaving their futures untouched."
            )

    async def _handle_stdout_line(self, line: bytes) -> None:
        try:
            if len(line) > BIG_PAYLOAD_THREAD_BYTES:
                message = await asyncio.to_thread(lambda raw=line: json.loads(raw.decode("utf-8")))
            else:
                message = json.loads(line.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            log(f"[{self.server_id}] ignored non-JSON MCP stdout.")
            return
        if not isinstance(message, dict):
            log(f"[{self.server_id}] ignored non-object MCP stdout message.")
            return
        if "method" in message:
            log(f"[{self.server_id}] ignored server-initiated MCP request.")
            return
        request_id = message.get("id")
        if type(request_id) is int:
            future = self._pending.get(request_id)
            if future and not future.done():
                future.set_result(message)

    async def _read_stderr(self) -> None:
        process = self.process
        if not process or not process.stderr:
            return
        try:
            while True:
                line = await process.stderr.readline()
                if not line:
                    break
                text = line.decode("utf-8", errors="replace").strip()
                if text:
                    log(f"[{self.server_id}] stderr: {text[:MAX_LOG_CHARS]}")
        except asyncio.CancelledError:
            raise
        except Exception as error:
            if self.process is process:
                self._stderr_failed = True
                self.error = f"MCP stderr read failed: {type(error).__name__}: {error}"
            log(f"[{self.server_id}] MCP stderr read failed: {type(error).__name__}: {error}")


def _stream_frame_size(frame: Dict[str, Any]) -> int:
    return len(json.dumps(frame, ensure_ascii=False).encode("utf-8"))


class _ByteBoundedEventQueue(asyncio.Queue):
    def __init__(self, maxsize: int, max_bytes: int) -> None:
        super().__init__(maxsize=maxsize)
        self.max_bytes = max_bytes
        self.queued_bytes = 0

    def put_nowait(self, item: Dict[str, Any]) -> None:
        size = _stream_frame_size(item)
        if size > self.max_bytes or self.queued_bytes + size > self.max_bytes:
            raise asyncio.QueueFull
        super().put_nowait(item)
        self.queued_bytes += size

    def get_nowait(self) -> Dict[str, Any]:
        item = super().get_nowait()
        self.queued_bytes -= _stream_frame_size(item)
        return item


class _ProgressTokenBucket:
    def __init__(
        self,
        capacity: int = PROGRESS_RATE_CAPACITY,
        refill_per_second: float = PROGRESS_RATE_PER_SECOND,
    ) -> None:
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self.tokens = float(capacity)
        self.updated_at = time.monotonic()

    def consume(self, now: Optional[float] = None) -> bool:
        now = time.monotonic() if now is None else now
        elapsed = max(0.0, now - self.updated_at)
        self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_per_second)
        self.updated_at = now
        if self.tokens < 1:
            return False
        self.tokens -= 1
        return True


class EventHub:
    """Fan-out of bridge progress frames to HTTP (SSE) and websocket consumers.

    Nothing here changes the tool result path: a frame is advisory only, so a slow or
    absent subscriber can never block or fail a tool call.
    """

    def __init__(self, backlog: int = STREAM_BACKLOG) -> None:
        self._backlog = backlog
        self._recent: List[Dict[str, Any]] = []
        self._recent_bytes = 0
        self._subs: set = set()
        self._seq = 0
        self._busy: Dict[str, Dict[str, Any]] = {}
        self._active_clients = 0

    def snapshot(self) -> Dict[str, Any]:
        # elapsed_ms is computed HERE, not stored: a consumer polling /status gets
        # a live "how long has this been running" number without doing clock math
        # against a `started` epoch it may render in another timezone.
        now = time.time()
        busy = []
        for entry in self._busy.values():
            row = dict(entry)
            started = row.get("started")
            if isinstance(started, (int, float)):
                row["elapsed_ms"] = int((now - started) * 1000)
            busy.append(row)
        completed = [
            frame for frame in reversed(self._recent)
            if frame.get("event") == "tool_end"
        ]
        last = completed[0] if completed else None
        recent_error = next(
            (
                frame for frame in completed
                if not frame.get("ok") and frame.get("error")
            ),
            None,
        )
        return {
            "seq": self._seq,
            "queue": len(self._busy),
            "busy": busy,
            "subscribers": len(self._subs),
            "active_clients": self._active_clients,
            "last_call": {
                "tool": last.get("tool"),
                "ok": bool(last.get("ok")),
                "duration_ms": last.get("ms"),
            } if last else None,
            "recent_error": {
                "tool": recent_error.get("tool"),
                "summary": " ".join(str(recent_error["error"]).split())[:200],
            } if recent_error else None,
        }

    def set_active_clients(self, count: int) -> None:
        self._active_clients = count

    def publish(self, event: str, **payload: Any) -> Dict[str, Any]:
        if event not in ALLOWED_STREAM_EVENTS:
            raise ValueError(f"Unsupported progress event: {event}")
        payload = {key: value for key, value in payload.items() if key not in {"seq", "at"}}
        self._seq += 1
        frame = {**payload, "seq": self._seq, "at": time.time(), "event": event}
        frame_size = _stream_frame_size(frame)
        if frame_size > MAX_STREAM_FRAME_BYTES:
            log(f"progress frame too large for event={event!r}; publishing truncated metadata")
            frame = {"seq": self._seq, "at": time.time(), "event": event, "truncated": True}
            frame_size = _stream_frame_size(frame)
        self._recent.append(frame)
        self._recent_bytes += frame_size
        while self._recent and (
            len(self._recent) > self._backlog
            or self._recent_bytes > MAX_STREAM_BACKLOG_BYTES
        ):
            removed = self._recent.pop(0)
            self._recent_bytes -= _stream_frame_size(removed)
        for queue in list(self._subs):
            try:
                queue.put_nowait(frame)
            except asyncio.QueueFull:
                # A stalled reader loses frames; it must never stall the bridge.
                pass
        return frame

    def begin(
        self,
        call_id: Any,
        tool: Optional[str],
        *,
        busy_key: Optional[str] = None,
        **extra: Any,
    ) -> Dict[str, Any]:
        entry = {"id": call_id, "tool": tool, "started": time.time(), **extra}
        self._busy[str(call_id) if busy_key is None else busy_key] = entry
        return self.publish("tool_start", **entry)

    def end(
        self,
        call_id: Any,
        ok: bool = True,
        *,
        busy_key: Optional[str] = None,
        **extra: Any,
    ) -> Dict[str, Any]:
        key = str(call_id) if busy_key is None else busy_key
        entry = self._busy.pop(key, {})
        started = entry.get("started", time.time())
        # Tokens are an ESTIMATE of the result text (chars/4): the bridge has no
        # tokenizer and the number is informational, not billed usage.
        chars = extra.get("chars")
        if isinstance(chars, int) and chars >= 0 and "tok" not in extra:
            extra["tok"] = chars // 4
        frame = {
            "id": call_id,
            "tool": entry.get("tool"),
            "ok": bool(ok),
            "ms": int((time.time() - started) * 1000),
            **extra,
        }
        return self.publish("tool_end", **frame)

    def busy_for(
        self,
        call_id: Any,
        *,
        busy_key: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        key = str(call_id) if busy_key is None else busy_key
        return self._busy.get(key)

    @contextlib.asynccontextmanager
    async def subscribe(self, since: int = 0):
        queue = _ByteBoundedEventQueue(
            maxsize=1024,
            max_bytes=MAX_STREAM_SUBSCRIBER_BYTES,
        )
        frames = [frame for frame in self._recent if frame["seq"] > since]
        selected = []
        selected_bytes = 0
        for frame in reversed(frames):
            size = _stream_frame_size(frame)
            if len(selected) >= queue.maxsize or selected_bytes + size > queue.max_bytes:
                continue
            selected.append(frame)
            selected_bytes += size
        for frame in reversed(selected):
            queue.put_nowait(frame)
        self._subs.add(queue)
        try:
            yield queue
        finally:
            self._subs.discard(queue)


class Bridge:
    def __init__(self) -> None:
        self.servers: Dict[str, MCPServer] = {}
        self.clients = set()
        self._client_tasks: set = set()
        self._client_lock = asyncio.Lock()
        self._server_lifecycle_lock = asyncio.Lock()
        self._catalog: List[Dict[str, Any]] = []
        self.hub = EventHub()
        # Replay guard state, keyed by a monotonic per-connection token instead of
        # id(websocket): the interpreter reuses an object id after a disconnect, and
        # an entry keyed by it would answer a later, unrelated connection.
        self._last_calls: Dict[int, Dict[str, Any]] = {}
        self._client_tokens: Dict[int, int] = {}
        self._next_client_token = 0
        self._next_busy_call_id = 0

    def load_config(self) -> Dict[str, Dict[str, Any]]:
        if not CONFIG_PATH.exists():
            return {}
        try:
            config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise RuntimeError(f"Could not read {CONFIG_PATH.name}: {error}") from error
        servers = config.get("mcpServers") if isinstance(config, dict) else None
        if not isinstance(servers, dict):
            raise RuntimeError(f"{CONFIG_PATH.name} must contain an object named mcpServers.")
        filtered = {
            server_id: value
            for server_id, value in servers.items()
            if isinstance(server_id, str)
            and isinstance(value, dict)
            and re.fullmatch(r"[A-Za-z0-9._-]{1,64}", server_id)
        }
        # Resolve relative command/args against the install folder so an exe-mode
        # config.example.json with bare names (vscode_mcp.exe, word_mcp.py) runs
        # its bundled servers; absolute paths (the production config.json) are
        # returned unchanged, so this is backward compatible.
        try:
            import valet_config

            return valet_config.resolve_servers({"mcpServers": filtered}, ROOT)["mcpServers"]
        except Exception as error:  # never break config loading over resolution
            log(f"config path resolution skipped: {type(error).__name__}: {error}")
            return filtered

    async def start_servers(self) -> None:
        async with self._server_lifecycle_lock:
            await self._start_servers_unlocked()

    async def _start_servers_unlocked(self) -> None:
        config = self.load_config()
        self.servers = {
            server_id: MCPServer(server_id, server_config)
            for server_id, server_config in config.items()
        }
        async def _start_one(server: MCPServer) -> None:
            try:
                await server.start()
            except Exception as error:
                server.error = str(error)
                log(f"[{server.server_id}] unexpected startup error: {error}")
            # Publish each server as soon as it is ready so slow ones do not block the rest.
            self._rebuild_catalog()
            await self.broadcast(self._connected_message())

        await asyncio.gather(*(_start_one(server) for server in self.servers.values()))
        self._rebuild_catalog()
        self._log_health()

    async def stop_servers(self) -> None:
        async with self._server_lifecycle_lock:
            await self._stop_servers_unlocked()

    async def _stop_servers_unlocked(self) -> None:
        await asyncio.gather(*(server.stop() for server in self.servers.values()))
        self.servers.clear()
        self._catalog = []

    def _rebuild_catalog(self) -> None:
        entries = []
        for server in self.servers.values():
            if server.alive:
                entries.extend((server.server_id, tool) for tool in server.tools)
        name_counts: Dict[str, int] = {}
        for _, tool in entries:
            name_counts[tool["name"]] = name_counts.get(tool["name"], 0) + 1
        self._catalog = []
        for server_id, tool in entries:
            bare_name = tool["name"]
            name = f"{server_id}/{bare_name}" if name_counts[bare_name] > 1 else bare_name
            self._catalog.append(
                {
                    "name": name,
                    "server": server_id,
                    "description": tool.get("description", ""),
                    "inputSchema": tool.get("inputSchema", {"type": "object", "properties": {}}),
                }
            )

    def _server_status(self) -> List[Dict[str, Any]]:
        return [
            {
                "id": server.server_id,
                "alive": server.alive,
                "tools": len(server.tools) if server.alive else 0,
            }
            for server in self.servers.values()
        ]

    def _log_health(self) -> None:
        ids = ", ".join(self.servers) or "none"
        active = ", ".join(server.server_id for server in self.servers.values() if server.alive) or "none"
        log(f"configured {len(self.servers)} MCP server(s): {ids}  (active: {active})")
        total = len(self._catalog)
        log(f"ready {total} tools available ({len(self.servers)} MCP server(s))")

    def _connected_message(self) -> Dict[str, Any]:
        return {
            "type": "connected",
            "bridge_version": BRIDGE_VERSION,
            "mcp_alive": any(server.alive for server in self.servers.values()),
            "tools": self._catalog,
            "servers": self._server_status(),
        }

    async def broadcast(self, message: Dict[str, Any]) -> None:
        async with self._client_lock:
            clients = list(self.clients)
        if not clients:
            return
        await asyncio.gather(
            *(self._send_client(client, message) for client in clients),
            return_exceptions=True,
        )

    async def _send_client(self, client: Any, message: Dict[str, Any]) -> None:
        try:
            text = message.get("text") if isinstance(message, dict) else None
            heavy = bool(
                isinstance(message, dict)
                and (
                    (isinstance(text, str) and len(text) > BIG_PAYLOAD_THREAD_BYTES)
                    or message.get("images")
                )
            )
            payload = await asyncio.to_thread(_json_line, message) if heavy else _json_line(message)
            await client.send(payload)
        except Exception as error:
            log(f"send to client failed: {type(error).__name__}: {str(error)[:200]}")

    async def handle_client(self, websocket: Any, _path: Optional[str] = None) -> None:
        origin = _websocket_origin(websocket)
        if not _origin_allowed(origin):
            # Defence in depth: even if a server was started without the handshake gate,
            # a page origin never reaches the request loop that can run tools.
            log(f"rejected websocket origin={origin!r} peer={getattr(websocket, 'remote_address', None)}")
            try:
                await websocket.close(code=1008, reason="Origin not allowed")
            except Exception:
                pass
            return
        async with self._client_lock:
            self.clients.add(websocket)
            self.hub.set_active_clients(len(self.clients))
        try:
            _hdr = {}
            _req = getattr(websocket, "request", None)
            if _req is not None and getattr(_req, "headers", None) is not None:
                _hdr = {k: _req.headers.get(k) for k in ("Origin", "User-Agent", "Sec-WebSocket-Protocol")}
            _peer = getattr(websocket, "remote_address", None)
        except Exception:
            _hdr, _peer = {}, None
        log(f"extension connected path={_path!r} peer={_peer} nclients={len(self.clients)} hdr={_hdr}")
        await self._send_client(websocket, self._connected_message())
        pending: set = set()
        limiter = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)
        client_task = asyncio.current_task()
        if client_task is not None:
            self._client_tasks.add(client_task)
        progress_bucket = _ProgressTokenBucket()
        progress_throttle_logged = False

        async def _run(request: Dict[str, Any]) -> None:
            async with limiter:
                try:
                    await self._handle_request(websocket, request)
                except asyncio.CancelledError:
                    raise
                except Exception as error:
                    log(f"request handler error: {error}")
                    if request.get("type") in ("stream", "progress"):
                        return
                    if request.get("type") == "call_tool":
                        response = {
                            "type": "tool_result",
                            "id": request.get("id"),
                            "ok": False,
                            "kind": "tool_error",
                            "error": f"Bridge error: {error}",
                        }
                    else:
                        response = {
                            "type": "error",
                            "id": request.get("id"),
                            "error": f"Bridge error: {error}",
                        }
                    await self._send_client(websocket, response)

        try:
            async for raw in websocket:
                try:
                    if len(raw) > BIG_PAYLOAD_THREAD_BYTES:
                        request = await asyncio.to_thread(json.loads, raw)
                    else:
                        request = json.loads(raw)
                except (TypeError, json.JSONDecodeError):
                    await self._send_client(websocket, {"type": "error", "error": "Invalid JSON request."})
                    continue
                if not isinstance(request, dict):
                    await self._send_client(websocket, {"type": "error", "error": "Request must be a JSON object."})
                    continue
                if request.get("type") in ("stream", "progress"):
                    if not progress_bucket.consume():
                        if not progress_throttle_logged:
                            log("progress rate limit exceeded; dropping frames for this client")
                            progress_throttle_logged = True
                        continue
                    progress_throttle_logged = False
                    try:
                        await self._handle_request(websocket, request)
                    except Exception as error:
                        log(f"fire-and-forget progress handler failed: {error}")
                    continue
                if len(pending) >= MAX_PENDING_REQUESTS_PER_CLIENT:
                    request_id = request.get("id")
                    if request.get("type") == "call_tool":
                        response = {
                            "type": "tool_result",
                            "id": request_id,
                            "ok": False,
                            "kind": "busy",
                            "error": "Too many pending requests for this connection.",
                        }
                    else:
                        response = {
                            "type": "error",
                            "id": request_id,
                            "error": "Too many pending requests for this connection.",
                        }
                    await self._send_client(websocket, response)
                    continue
                task = asyncio.create_task(_run(request))
                pending.add(task)
                task.add_done_callback(pending.discard)
        finally:
            for task in list(pending):
                task.cancel()
            if pending:
                await asyncio.gather(*pending, return_exceptions=True)
            async with self._client_lock:
                self.clients.discard(websocket)
                self.hub.set_active_clients(len(self.clients))
            self._forget_client(websocket)
            if client_task is not None:
                self._client_tasks.discard(client_task)
            log("extension disconnected")

    async def cancel_client_tasks(self) -> None:
        current = asyncio.current_task()
        tasks = [
            task for task in self._client_tasks
            if task is not current and not task.done()
        ]
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    def _client_token(self, websocket: Any) -> int:
        """Stable id for one live connection, used to key the replay cache.

        `id(websocket)` alone is not safe across connections: CPython reuses an
        object id once the socket is gone, so an entry left behind by a previous
        connection could answer a new one. A monotonic token, discarded in
        `_forget_client`, cannot outlive its socket.
        """
        key = id(websocket)
        token = self._client_tokens.get(key)
        if token is None:
            self._next_client_token += 1
            token = self._next_client_token
            self._client_tokens[key] = token
        return token

    def _forget_client(self, websocket: Any) -> None:
        """Drop every piece of per-connection state when the socket closes."""
        key = id(websocket)
        token = self._client_tokens.pop(key, None)
        if token is not None:
            self._last_calls.pop(token, None)

    async def _handle_request(self, websocket: Any, request: Dict[str, Any]) -> None:
        request_id = request.get("id")
        kind = request.get("type")
        if kind == "call_tool":
            try:
                peer = getattr(websocket, "remote_address", None)
            except Exception:
                peer = None
            log(f"[call] conn={id(websocket) % 100000} peer={peer} keys={sorted(request.keys())}")
        if kind == "ping":
            await self._send_client(websocket, {"type": "pong", "id": request_id})
        elif kind == "list_tools":
            await self._send_client(
                websocket,
                {
                    **self._connected_message(),
                    "type": "tools",
                    "id": request_id,
                },
            )
        elif kind == "call_tool":
            await self._call_tool(websocket, request)
        elif kind == "restart_mcp":
            try:
                async with self._server_lifecycle_lock:
                    await self._stop_servers_unlocked()
                    await self._start_servers_unlocked()
                response = {
                    "type": "mcp_status",
                    "id": request_id,
                    "ok": True,
                    "alive": any(server.alive for server in self.servers.values()),
                    "tools": self._catalog,
                    "servers": self._server_status(),
                }
            except Exception as error:
                log(f"MCP restart failed: {type(error).__name__}: {error}")
                response = {"type": "mcp_status", "id": request_id, "ok": False, "alive": False, "error": str(error)}
            await self._send_client(websocket, response)
            await self.broadcast(self._connected_message())
        elif kind in ("stream", "progress"):
            # Fire-and-forget progress frame (from the extension or any client): relay it
            # to every websocket client and to the HTTP /events subscribers. No reply is
            # sent - the sender already moved on, and a reply would look like a result.
            nested = request.get("frame")
            payload = {k: v for k, v in request.items() if k not in ("type", "frame", "id")}
            if isinstance(nested, dict):
                payload.update(nested)
            event = payload.pop("event", None) or ("stream" if kind == "stream" else "progress")
            if not isinstance(event, str) or event not in ALLOWED_STREAM_EVENTS:
                log(f"rejected progress event={event!r}")
                return
            for reserved in ("seq", "at", "self"):
                payload.pop(reserved, None)
            self.hub.publish(event, **payload)
        elif kind == "stream_status":
            await self._send_client(
                websocket,
                {"type": "stream_status", "id": request_id, **self.hub.snapshot()},
            )
        else:
            await self._send_client(
                websocket,
                {"type": "error", "id": request_id, "error": f"Unknown bridge request: {kind}"},
            )

    async def _call_tool(self, websocket: Any, request: Dict[str, Any]) -> None:
        request_id = request.get("id")
        name = request.get("name")
        arguments = request.get("arguments") or {}
        if not isinstance(name, str) or not isinstance(arguments, dict):
            await self._send_client(
                websocket,
                {"type": "tool_result", "id": request_id, "ok": False, "error": "Invalid tool call."},
            )
            return
        timeout = request.get("timeout", 120000)
        try:
            if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
                raise ValueError
            timeout_ms = float(timeout)
            if not math.isfinite(timeout_ms) or timeout_ms <= 0:
                raise ValueError
        except (OverflowError, TypeError, ValueError):
            await self._send_client(
                websocket,
                {
                    "type": "tool_result",
                    "id": request_id,
                    "ok": False,
                    "error": "Invalid timeout: expected a finite positive number of milliseconds.",
                },
            )
            return
        timeout_seconds = min(
            max(timeout_ms / 1000, 1.0),
            MAX_MCP_TOOL_TIMEOUT_SECONDS,
        )
        if timeout_seconds == MAX_MCP_TOOL_TIMEOUT_SECONDS:
            timeout_seconds += MCP_TOOL_TIMEOUT_MARGIN_SECONDS
        turn = request.get("turn")
        if isinstance(turn, str):
            turn = turn.strip() or None
        else:
            turn = None
        server, tool_name = self._resolve_tool(name)
        matching_servers = []
        if server is None and "/" not in name:
            matching_servers = [
                candidate
                for candidate in self.servers.values()
                if candidate.alive and any(
                    tool.get("name") == name for tool in candidate.tools
                )
            ]
        # Isolation: the extension states which server is selected. The bridge refuses to
        # run a tool that belongs to any other server (requests without the field keep
        # the old behaviour).
        allowed = request.get("server")
        if isinstance(allowed, str) and allowed:
            if server is None and "/" not in name:
                allowed_server = self.servers.get(allowed)
                if allowed_server and allowed_server.alive and any(t["name"] == name for t in allowed_server.tools):
                    server, tool_name = allowed_server, name
            if server is not None and server.server_id != allowed:
                await self._send_client(
                    websocket,
                    {
                        "type": "tool_result",
                        "id": request_id,
                        "ok": False,
                        "kind": "unknown_tool",
                        "error": f"MCP tool not available for the selected server: {name}",
                    },
                )
                return
            if server is None:
                await self._send_client(
                    websocket,
                    {
                        "type": "tool_result",
                        "id": request_id,
                        "ok": False,
                        "kind": "unknown_tool",
                        "error": f"MCP tool not available for the selected server: {name}",
                    },
                )
                return
        if not server:
            if len(matching_servers) > 1:
                await self._send_client(
                    websocket,
                    {
                        "type": "tool_result",
                        "id": request_id,
                        "ok": False,
                        "kind": "ambiguous_tool",
                        "error": (
                            f"MCP tool name is ambiguous: {name}. Specify the "
                            "'server' field or use 'server/tool' syntax."
                        ),
                    },
                )
                return
            await self._send_client(
                websocket,
                {
                    "type": "tool_result",
                    "id": request_id,
                    "ok": False,
                    "kind": "unknown_tool",
                    "error": f"Unknown or unavailable MCP tool: {name}",
                },
            )
            return
        tool_info = next(
            (tool for tool in server.tools if tool.get("name") == tool_name),
            {},
        )
        annotations = tool_info.get("annotations")
        cacheable = (
            isinstance(annotations, dict)
            and annotations.get("readOnlyHint") is True
        )
        sig = None
        replay_ttl = TURNLESS_REPLAY_TTL
        if cacheable:
            try:
                signature = {"n": name, "a": arguments, "s": server.server_id}
                if turn:
                    signature["t"] = turn
                    replay_ttl = DUPLICATE_CALL_TTL
                sig = json.dumps(signature, sort_keys=True, ensure_ascii=False)
            except (TypeError, ValueError):
                sig = None

        client_key = self._client_token(websocket)
        now = time.time()
        for stale_key in [
            key
            for key, value in self._last_calls.items()
            if now - value.get("at", 0) > DUPLICATE_CALL_TTL
        ]:
            self._last_calls.pop(stale_key, None)
        last = self._last_calls.get(client_key)
        if (
            request.get("force") is not True
            and sig
            and last
            and last.get("sig") == sig
            and now - last.get("at", 0) <= replay_ttl
        ):
            cached = dict(last.get("response") or {})
            if cached:
                cached["id"] = request_id
                cached["duplicate"] = True
                await self._send_client(websocket, cached)
                log(f"<- {name} (repeated identical read-only call - answered from previous result)")
                return
        self._last_calls.pop(client_key, None)
        self._next_busy_call_id += 1
        call_id = (
            request_id
            if request_id is not None
            else f"{tool_name}-{self._next_busy_call_id}"
        )
        busy_key = f"{client_key}:{self._next_busy_call_id}"
        self.hub.begin(call_id, name, busy_key=busy_key, server=server.server_id)
        # Every begun call must be finalised exactly once. A websocket drop cancels
        # the pending request task, which surfaces here as CancelledError and is not
        # an ordinary failure: without this `finally` the busy entry outlived its
        # socket and /status kept reporting a tool that was no longer running.
        # `hub.end` pops the entry, so one terminal `tool_end` is published per call
        # no matter which way the work below ends.
        end_ok = False
        end_extra: Dict[str, Any] = {}
        response: Optional[Dict[str, Any]] = None
        try:
            result = await server.call_tool(tool_name, arguments, timeout_seconds)
            text_parts = []
            images = []
            for item in result.get("content", []):
                if not isinstance(item, dict):
                    continue
                if item.get("type") == "text" and isinstance(item.get("text"), str):
                    text_parts.append(item["text"])
                elif item.get("type") == "image" and isinstance(item.get("data"), str):
                    images.append(
                        {
                            "data": item["data"],
                            "mimeType": item.get("mimeType", "image/png"),
                        }
                    )
            structured = result.get("structuredContent")
            if not text_parts and structured is not None:
                text_parts.append(json.dumps(structured, ensure_ascii=False))
            text = "\n".join(text_parts)
            if result.get("isError"):
                response = {
                    "type": "tool_result",
                    "id": request_id,
                    "ok": False,
                    "error": text or "MCP tool failed.",
                }
            else:
                response = {"type": "tool_result", "id": request_id, "ok": True, "text": text, "images": images}
                if sig:
                    self._last_calls[client_key] = {
                        "sig": sig,
                        "at": time.time(),
                        "response": {"type": "tool_result", "ok": True, "text": text, "images": images},
                    }
            end_ok = not result.get("isError")
            end_extra = {"chars": len(text)}
            if not end_ok:
                end_extra["error"] = " ".join((text or "MCP tool failed.").split())[:200]
            log(f"<- {name} ({text[:120].replace(chr(10), ' ')})")
        except (asyncio.TimeoutError, RuntimeError, OSError, ValueError) as error:
            message = str(error)
            end_extra = {"error": message[:200]}
            response = {
                "type": "tool_result",
                "id": request_id,
                "ok": False,
                "kind": "timeout" if isinstance(error, asyncio.TimeoutError) else "tool_error",
                "error": message,
            }
            log(f"<- {name} ERROR: {message[:MAX_LOG_CHARS]}")
        except asyncio.CancelledError:
            # The client went away mid-call, so there is nobody to answer, but the
            # busy entry must not survive the socket. The `finally` below clears it;
            # cancellation itself is re-raised (see handle_client).
            end_extra = {"error": "cancelled"}
            raise
        except Exception as error:
            # An unexpected bug in a provider must not leave the queue stuck either.
            message = f"{type(error).__name__}: {error}"
            end_extra = {"error": message[:200]}
            response = {
                "type": "tool_result",
                "id": request_id,
                "ok": False,
                "kind": "tool_error",
                "error": f"Bridge error: {message}",
            }
            log(f"<- {name} UNEXPECTED: {message[:MAX_LOG_CHARS]}")
        finally:
            self.hub.end(call_id, ok=end_ok, busy_key=busy_key, **end_extra)
        if response is not None:
            try:
                await self._send_client(websocket, response)
            except asyncio.CancelledError:
                raise
            except Exception as error:
                log(f"tool result delivery failed: {type(error).__name__}: {str(error)[:200]}")

    def _resolve_tool(self, name: str) -> Tuple[Optional[MCPServer], str]:
        if "/" in name:
            server_id, bare_name = name.split("/", 1)
            server = self.servers.get(server_id)
            if server and server.alive and any(tool["name"] == bare_name for tool in server.tools):
                return server, bare_name
        matches = [
            (server, tool)
            for server in self.servers.values()
            if server.alive
            for tool in server.tools
            if tool["name"] == name
        ]
        if len(matches) == 1:
            return matches[0][0], name
        return None, name

def _build_stream_app(hub: "EventHub") -> Any:
    """Build the progress app without binding a port.

    Kept apart from ``_start_stream_server`` so a test can inspect the route table
    of the real app. The channel is deliberately read-only: no route accepts a
    frame, so a web page open in the same browser cannot inject into the live
    view through a plain POST that skips the CORS preflight.
    """
    from aiohttp import web

    def _stream_origin_gate(request: Any) -> Optional[Any]:
        # The live view is read-only, but /status leaks version, tool catalogue,
        # workspace activity and /events streams it. A bare ACAO "*" let any web
        # page in the same browser read them. Apply the same origin policy as the
        # WebSocket handshake: navigations (no Origin) and listed extension origins
        # pass; foreign sites get a 403 before any data is produced.
        host = request.headers.get("Host", "").strip().casefold()
        transport = request.transport
        socket_name = transport.get_extra_info("sockname") if transport else None
        bound_port = socket_name[1] if isinstance(socket_name, tuple) and len(socket_name) > 1 else None
        allowed_hosts = (
            {f"127.0.0.1:{bound_port}", f"localhost:{bound_port}"}
            if isinstance(bound_port, int)
            else set()
        )
        if host not in allowed_hosts:
            log(f"rejected stream host={host!r} path={request.path!r}")
            return web.Response(status=403, text="Host not allowed.\n")
        origin = request.headers.get("Origin")
        if _origin_allowed(origin):
            return None
        log(f"rejected stream origin={origin!r} path={request.path!r}")
        return web.Response(status=403, text="Origin not allowed.\n")

    def _stream_cors_headers(request: Any) -> Dict[str, str]:
        # Echo only an allowed Origin. No Origin header (navigations, curl, the
        # same-origin live view) needs no CORS grant.
        origin = request.headers.get("Origin")
        if origin and _origin_allowed(origin):
            return {"Access-Control-Allow-Origin": origin, "Vary": "Origin"}
        return {}

    async def events(request: Any) -> Any:
        denied = _stream_origin_gate(request)
        if denied is not None:
            return denied
        try:
            since_value = request.headers.get("Last-Event-ID") or request.query.get("since", "0")
            since = int(since_value)
        except (TypeError, ValueError):
            since = 0
        response = web.StreamResponse(
            status=200,
            headers={
                "Content-Type": "text/event-stream",
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
                **_stream_cors_headers(request),
            },
        )
        try:
            await response.prepare(request)
            async with hub.subscribe(since) as queue:
                await response.write(b": connected\n\n")
                while True:
                    try:
                        frame = await asyncio.wait_for(queue.get(), timeout=15)
                    except asyncio.TimeoutError:
                        await response.write(b": ping\n\n")
                        continue
                    except asyncio.CancelledError:
                        raise
                    body = json.dumps(frame, ensure_ascii=False)
                    event = str(frame["event"]).replace("\r", "").replace("\n", "")
                    chunk = f"id: {frame['seq']}\nevent: {event}\ndata: {body}\n\n"
                    await response.write(chunk.encode("utf-8"))
        except asyncio.CancelledError:
            raise
        except (ConnectionResetError, BrokenPipeError):
            return response
        return response

    async def status(request: Any) -> Any:
        denied = _stream_origin_gate(request)
        if denied is not None:
            return denied
        # CORS so an allowed extension origin (chrome-extension://) can poll it; the
        # header echoes the request Origin instead of a blanket "*".
        return web.json_response(
            {"version": BRIDGE_VERSION, **hub.snapshot()},
            headers=_stream_cors_headers(request),
        )

    async def index(request: Any) -> Any:
        denied = _stream_origin_gate(request)
        if denied is not None:
            return denied
        # One-page live view: no build step, no dependency, just what /status and
        # /events already expose, so "agent working" can be watched in a browser
        # tab instead of tailing JSON in a terminal.
        return web.Response(text=INDEX_HTML, content_type="text/html")

    app = web.Application()
    app.router.add_get("/", index)
    app.router.add_get("/events", events)
    app.router.add_get("/stream", events)
    app.router.add_get("/status", status)
    return app


async def _start_stream_server(hub: "EventHub", stream_port: Optional[int] = None) -> Any:
    """Plain HTTP side channel so progress can be watched while a call is still running.

    GET /events (SSE, also /stream) replays the recent backlog then streams live frames;
    GET /status gives a one-shot snapshot; GET / serves the one-page live view. Every
    write is advisory - a dead reader can never fail a tool call.
    """
    from aiohttp import web

    stream_port = STREAM_PORT if stream_port is None else stream_port
    runner = web.AppRunner(_build_stream_app(hub), access_log=None)
    await runner.setup()
    site = web.TCPSite(runner, STREAM_HOST, stream_port)
    await site.start()
    log(f"progress channel: http://{STREAM_HOST}:{stream_port}/ (live view), /events (SSE), /status")
    return runner


async def _serve_bridge(bridge_instance: "Bridge", port: Optional[int] = None) -> Any:
    """Start the extension WebSocket server with the origin gate already attached."""
    port = PORT if port is None else port
    gate = _build_origin_gate()
    options = dict(
        process_request=gate,
        max_size=128 * 1024 * 1024,
        max_queue=256,
        ping_interval=20,
        ping_timeout=90,
    )
    try:
        return await websockets.serve(bridge_instance.handle_client, HOSTS, port, **options)
    except Exception as error:
        log(
            f"WebSocket bind on {HOSTS!r}:{port} failed "
            f"({type(error).__name__}: {error}); retrying on 127.0.0.1."
        )
        return await websockets.serve(bridge_instance.handle_client, "127.0.0.1", port, **options)


def request_stop(stop_event: "asyncio.Event", loop: "asyncio.AbstractEventLoop") -> None:
    """Ask a running bridge to shut down from another thread (the tray)."""
    loop.call_soon_threadsafe(stop_event.set)


async def run(stop_event: Optional["asyncio.Event"] = None) -> None:
    """Run the bridge until *stop_event* is set (or a signal arrives).

    When a caller supplies *stop_event* (the tray owns one), the bridge does not
    install its own signal handlers' event; instead the caller can stop it with
    request_stop(). The CLI path passes None and keeps the previous behavior.
    """
    if websockets is None:
        raise RuntimeError(
            "The 'websockets' package is required. Install it with "
            f"'{sys.executable} -m pip install websockets'."
        )
    if not ALLOWED_EXTENSION_IDS:
        log(
            "SECURITY WARNING: ZS_BRIDGE_ALLOWED_EXTENSION_IDS is empty; "
            "all extension origins are allowed."
        )
    bridge = Bridge()
    server = await _serve_bridge(bridge)
    listening_msg = f"listening on ws://127.0.0.1:{PORT}"
    try:
        opened = {sock.getsockname()[0] for sock in (server.sockets or [])}
        if "::1" in opened or "::" in opened:
            listening_msg = f"listening on ws://127.0.0.1:{PORT} and ws://[::1]:{PORT}"
    except Exception:
        pass
    log(f"Valet bridge v{BRIDGE_VERSION}")
    log(f"{listening_msg} - load the extension and open a supported AI chat")
    stream_runner = None
    try:
        stream_runner = await _start_stream_server(bridge.hub)
    except Exception as error:  # never let the side channel stop the bridge
        log(f"progress channel disabled: {type(error).__name__}: {error}")
    loop = asyncio.get_running_loop()
    if stop_event is None:
        stop_event = asyncio.Event()
    async def _startup_then_monitor() -> None:
        # Servers start in parallel after the websocket is already listening;
        # the monitor only begins once the initial startup has finished.
        try:
            await bridge.start_servers()
        except RuntimeError as error:
            log(f"config error: {error}")
        await _monitor_servers(bridge)

    monitor_task = asyncio.create_task(_startup_then_monitor())
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, stop_event.set)
        except (NotImplementedError, RuntimeError):
            pass
    try:
        await stop_event.wait()
    finally:
        monitor_task.cancel()
        await asyncio.gather(monitor_task, return_exceptions=True)
        if stream_runner is not None:
            try:
                await asyncio.wait_for(
                    stream_runner.cleanup(),
                    timeout=STREAM_CLEANUP_TIMEOUT,
                )
            except Exception as error:
                log(f"stream shutdown failed: {type(error).__name__}: {error}")
        try:
            await bridge.cancel_client_tasks()
        except Exception as error:
            log(f"websocket client shutdown failed: {type(error).__name__}: {error}")
        try:
            server.close(close_connections=True)
        except Exception as error:
            log(f"websocket close failed: {type(error).__name__}: {error}")
        try:
            await server.wait_closed()
        except Exception as error:
            log(f"websocket shutdown failed: {type(error).__name__}: {error}")
        try:
            await bridge.stop_servers()
        except Exception as error:
            log(f"MCP shutdown failed: {type(error).__name__}: {error}")
        log("bridge stopped")


async def _monitor_servers(bridge: Bridge) -> None:
    failures: Dict[str, int] = {}
    next_try: Dict[str, float] = {}

    def _state() -> Tuple[Tuple[str, bool], ...]:
        return tuple(sorted((s.server_id, s.alive) for s in bridge.servers.values()))

    last_state = _state()
    while True:
        await asyncio.sleep(5)
        try:
            for server in list(bridge.servers.values()):
                sid = server.server_id
                if server.alive:
                    failures.pop(sid, None)
                    next_try.pop(sid, None)
                    continue
                if time.monotonic() < next_try.get(sid, 0.0):
                    continue
                count = failures.get(sid, 0)
                if count < 3 or count % 20 == 0:
                    log(f"[{sid}] MCP server disconnected; restarting (attempt {count + 1}).")
                try:
                    async with bridge._server_lifecycle_lock:
                        if bridge.servers.get(sid) is not server:
                            continue
                        ok = await server.start()
                except Exception as error:
                    server.error = str(error)
                    log(f"[{sid}] unexpected restart error: {error}")
                    ok = False
                if ok:
                    failures.pop(sid, None)
                    next_try.pop(sid, None)
                else:
                    failures[sid] = count + 1
                    delay = min(300.0, 5.0 * (2 ** min(count, 6)))
                    next_try[sid] = time.monotonic() + delay
            state = _state()
            if state != last_state:
                last_state = state
                bridge._rebuild_catalog()
                bridge._log_health()
                await asyncio.wait_for(
                    bridge.broadcast(bridge._connected_message()),
                    timeout=MONITOR_BROADCAST_TIMEOUT,
                )
        except asyncio.CancelledError:
            raise
        except Exception as error:
            log(f"bridge monitor iteration failed: {type(error).__name__}: {error}")


if __name__ == "__main__":
    try:
        asyncio.run(run())
    except (OSError, RuntimeError, ValueError) as error:
        log(f"FATAL: {error}")
        raise SystemExit(1)
