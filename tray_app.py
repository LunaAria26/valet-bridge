#!/usr/bin/env python3
"""Valet Bridge tray entry point (minimal, F3).

Runs the bridge on a background thread with its own Proactor event loop and
shows a system-tray icon in the main thread. The icon is drawn with Pillow and
is green (idle), yellow (busy) or red (bridge unreachable), so the user can see
state at a glance without a console window.

Design notes:
- pystray is imported lazily inside main()/run_tray(), so importing this module
  (for tests, or in a build that only runs `valet.exe --mcp ...`) never touches
  the GUI stack.
- The bridge owns its own asyncio loop and stop event; stop is requested across
  threads with bridge.request_stop().
- A single-instance mutex and a kill-on-close Job Object (valet_lifecycle) keep
  one tray per install and make MCP children die with the tray.
"""

import asyncio
import sys
import threading
import time
import webbrowser
from typing import Optional

import bridge
import valet_lifecycle as life

# Icon colors per state. Kept as RGB tuples so draw_icon has no dependency on
# named colors and tests can assert exact values.
STATE_COLORS = {
    "idle": (46, 160, 90),    # green: running, nothing in flight
    "busy": (222, 176, 32),   # yellow: a tool call is running
    "error": (200, 60, 60),   # red: bridge unreachable / server down
}
DEFAULT_STATE = "error"
STATUS_POLL_SECONDS = 2.0


def live_view_url(stream_port: int) -> str:
    return f"http://127.0.0.1:{stream_port}/"


def draw_icon(state: str, size: int = 64):
    """Draw the tray icon as a filled circle in the state color.

    Returned as a PIL.Image; pystray accepts it directly. Importing PIL here
    keeps the rest of the module importable without Pillow.
    """
    from PIL import Image, ImageDraw

    color = STATE_COLORS.get(state, STATE_COLORS["error"])
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    margin = max(2, size // 10)
    draw.ellipse(
        (margin, margin, size - margin, size - margin),
        fill=color + (255,),
    )
    # A small darker core gives the flat circle a bit of depth on light and dark
    # taskbars without needing an image asset in the repo.
    core = size // 2 - size // 8
    draw.ellipse(
        (core, core, size - core, size - core),
        fill=tuple(max(0, c - 40) for c in color) + (255,),
    )
    return image


def state_from_status(status: Optional[dict]) -> str:
    """Map a /status payload (or None when unreachable) to an icon state."""
    if status is None:
        return "error"
    try:
        queue = int(status.get("queue") or 0)
    except (TypeError, ValueError):
        queue = 0
    return "busy" if queue > 0 else "idle"


def fetch_status(stream_port: int, timeout: float = 1.5) -> Optional[dict]:
    """Read /status from the live-view port; return None if unreachable."""
    import json
    import urllib.request

    url = f"http://127.0.0.1:{stream_port}/status"
    try:
        raw = urllib.request.urlopen(url, timeout=timeout).read().decode("utf-8")
        data = json.loads(raw)
        return data if isinstance(data, dict) else None
    except Exception:
        return None


class TrayApp:
    """Owns the background bridge thread, the mutex/job, and the tray icon."""

    def __init__(self, settings: Optional["bridge.Settings"] = None) -> None:
        self.settings = settings or bridge.load_settings()
        self.stream_port = self.settings.stream_port
        self.mutex = life.SingleInstanceMutex(
            life.default_mutex_name(str(bridge.ROOT))
        )
        self.job = life.JobObject()
        self._bridge_thread: Optional[threading.Thread] = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._stop_event: Optional[asyncio.Event] = None
        self._ready = threading.Event()
        self._icon = None
        self._stop_poll = threading.Event()

    # ---- lifecycle -----------------------------------------------------

    def already_running(self) -> bool:
        return not self.mutex.acquire()

    def start_bridge(self) -> None:
        """Start the bridge on a dedicated thread with a Proactor event loop."""
        bridge.apply_settings(self.settings)
        bridge.add_child_spawn_hook(self._on_child_spawn)
        self._bridge_thread = threading.Thread(
            target=self._run_bridge, name="valet-bridge", daemon=True
        )
        self._bridge_thread.start()
        self._ready.wait(timeout=15)

    def _on_child_spawn(self, pid: int) -> None:
        # Assigning the child to the kill-on-close job makes it die with the tray.
        try:
            self.job.assign(pid)
        except Exception:
            pass

    def _run_bridge(self) -> None:
        if sys.platform == "win32":
            try:
                asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
            except Exception:
                pass
        loop = asyncio.new_event_loop()
        self._loop = loop
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(self._bridge_main())
        finally:
            try:
                loop.close()
            finally:
                self._loop = None

    async def _bridge_main(self) -> None:
        self._stop_event = asyncio.Event()
        self._ready.set()
        try:
            await bridge.run(self._stop_event)
        except Exception as error:  # surfaced through the icon as error state
            bridge.log(f"tray bridge error: {type(error).__name__}: {error}")

    def stop_bridge(self, timeout: float = 8.0) -> None:
        loop = self._loop
        stop_event = self._stop_event
        if loop is not None and stop_event is not None:
            try:
                loop.call_soon_threadsafe(stop_event.set)
            except Exception:
                pass
        thread = self._bridge_thread
        if thread is not None:
            thread.join(timeout)
        # Bounded fallback: only if a clean stop did not finish, force-kill the
        # child PIDs this tray registered (never by image or port).
        if thread is not None and thread.is_alive():
            self.job.close()

    # ---- tray ----------------------------------------------------------

    def _poll_state(self) -> None:
        while not self._stop_poll.is_set():
            status = fetch_status(self.stream_port)
            state = state_from_status(status)
            self._update_icon(state, status)
            self._stop_poll.wait(STATUS_POLL_SECONDS)

    def _update_icon(self, state: str, status: Optional[dict]) -> None:
        icon = self._icon
        if icon is None:
            return
        try:
            icon.icon = draw_icon(state)
            if state == "error":
                icon.title = "Valet Bridge - unreachable"
            elif state == "busy":
                icon.title = f"Valet Bridge - busy ({status.get('queue', 0)})"
            else:
                icon.title = "Valet Bridge - running"
        except Exception:
            pass

    def open_live_view(self) -> None:
        try:
            webbrowser.open(live_view_url(self.stream_port))
        except Exception:
            pass

    def build_menu(self):
        import pystray

        return pystray.Menu(
            pystray.MenuItem("Open live view", self._menu_open, default=True),
            pystray.MenuItem("Quit", self._menu_quit),
        )

    def _menu_open(self, _icon=None, _item=None) -> None:
        self.open_live_view()

    def _menu_quit(self, icon=None, _item=None) -> None:
        self.shutdown()
        if icon is not None:
            try:
                icon.stop()
            except Exception:
                pass

    def shutdown(self) -> None:
        self._stop_poll.set()
        self.stop_bridge()
        try:
            self.mutex.release()
        except Exception:
            pass
        try:
            self.job.close()
        except Exception:
            pass

    def run_tray(self) -> None:
        import pystray

        self._icon = pystray.Icon(
            "valet_bridge",
            draw_icon(DEFAULT_STATE),
            "Valet Bridge - starting",
            menu=self.build_menu(),
        )
        poller = threading.Thread(target=self._poll_state, name="valet-status", daemon=True)
        poller.start()
        try:
            self._icon.run()
        finally:
            self._stop_poll.set()


def main() -> int:
    app = TrayApp()
    if app.already_running():
        # Second launch: do not start a rival bridge; show the running one instead.
        app.open_live_view()
        print("Valet Bridge is already running; opened the live view.")
        return 0
    if not app.job.create():
        bridge.log("warn: could not create job object; children may outlive the tray")
    app.start_bridge()
    try:
        app.run_tray()
    finally:
        app.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
