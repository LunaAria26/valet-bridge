import asyncio
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import bridge


class LogSafetyTests(unittest.TestCase):
    def test_log_does_not_raise_when_stdout_is_none(self):
        # A --noconsole PyInstaller build has sys.stdout set to None.
        with patch.object(sys, "stdout", None), patch.object(bridge.logging, "info") as info:
            bridge.log("hello from a windowless build")
        info.assert_called_once_with("hello from a windowless build")


class LogRotationTests(unittest.TestCase):
    def test_file_logger_rotates_and_keeps_configured_backups(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bridge.log"
            with patch.object(bridge, "LOG_MAX_BYTES", 128), patch.object(
                bridge, "LOG_BACKUP_COUNT", 2
            ):
                handler = bridge._configure_logging(path)
            try:
                for index in range(8):
                    record = bridge.logging.LogRecord(
                        "test", bridge.logging.INFO, __file__, 1,
                        f"message {index} " + ("x" * 40), (), None,
                    )
                    handler.emit(record)
            finally:
                logging_root = bridge.logging.getLogger()
                logging_root.removeHandler(handler)
                handler.close()

            self.assertTrue(path.is_file())
            self.assertTrue(Path(f"{path}.1").is_file())
            self.assertLessEqual(path.stat().st_size, 128)


class SettingsTests(unittest.TestCase):
    def test_default_allowlist_is_not_empty(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("ZS_BRIDGE_ALLOWED_EXTENSION_IDS", None)
            settings = bridge.load_settings()
        self.assertIn(bridge.DEFAULT_EXTENSION_ID, settings.allowed_extension_ids)
        self.assertTrue(settings.allowed_extension_ids)

    def test_env_var_overrides_default_allowlist(self):
        with patch.dict(os.environ, {"ZS_BRIDGE_ALLOWED_EXTENSION_IDS": "abc,def"}):
            settings = bridge.load_settings()
        self.assertEqual(settings.allowed_extension_ids, frozenset({"abc", "def"}))

    def test_env_port_and_stream_port_override(self):
        with patch.dict(os.environ, {"ZS_BRIDGE_PORT": "19999", "ZS_BRIDGE_STREAM_PORT": "19998"}):
            settings = bridge.load_settings()
        self.assertEqual(settings.port, 19999)
        self.assertEqual(settings.stream_port, 19998)

    def test_stream_port_defaults_to_port_plus_one(self):
        env = {k: v for k, v in os.environ.items() if k != "ZS_BRIDGE_STREAM_PORT"}
        env["ZS_BRIDGE_PORT"] = "18500"
        with patch.dict(os.environ, env, clear=True):
            settings = bridge.load_settings()
        self.assertEqual(settings.stream_port, 18501)

    def test_apply_settings_publishes_to_module_constants(self):
        original = (bridge.PORT, bridge.STREAM_PORT, bridge.ALLOWED_EXTENSION_IDS, bridge.EXTRA_ORIGINS)
        try:
            bridge.apply_settings(
                bridge.Settings(
                    port=12345,
                    stream_port=12346,
                    allowed_extension_ids=frozenset({"xyz"}),
                    extra_origins=("https://example.test",),
                )
            )
            self.assertEqual(bridge.PORT, 12345)
            self.assertEqual(bridge.STREAM_PORT, 12346)
            self.assertEqual(bridge.ALLOWED_EXTENSION_IDS, frozenset({"xyz"}))
            self.assertEqual(bridge.EXTRA_ORIGINS, ("https://example.test",))
        finally:
            bridge.PORT, bridge.STREAM_PORT = original[0], original[1]
            bridge.ALLOWED_EXTENSION_IDS, bridge.EXTRA_ORIGINS = original[2], original[3]


class ExternalStopEventTests(unittest.IsolatedAsyncioTestCase):
    async def test_external_stop_event_stops_run(self):
        original = (bridge.PORT, bridge.STREAM_PORT, bridge.ALLOWED_EXTENSION_IDS, bridge.EXTRA_ORIGINS)
        # Bind ephemeral ports so the test never touches production 18613/18614.
        bridge.apply_settings(
            bridge.Settings(
                port=0,
                stream_port=0,
                allowed_extension_ids=original[2],
                extra_origins=original[3],
            )
        )
        async def _no_start(self) -> None:
            return None

        async def _idle_monitor(_bridge) -> None:
            while True:
                await asyncio.sleep(3600)

        stop_event = asyncio.Event()
        patchers = [
            patch.object(bridge.Bridge, "start_servers", _no_start),
            patch.object(bridge, "_monitor_servers", _idle_monitor),
        ]
        for patcher in patchers:
            patcher.start()
        task = asyncio.create_task(bridge.run(stop_event))
        try:
            # Give run() time to bind and reach its wait on the stop event.
            for _ in range(50):
                await asyncio.sleep(0.05)
                if not task.done():
                    break
            self.assertFalse(task.done(), "run() exited before stop was requested")
            stop_event.set()
            await asyncio.wait_for(task, timeout=10)
        finally:
            if not task.done():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
            for patcher in patchers:
                patcher.stop()
            bridge.PORT, bridge.STREAM_PORT = original[0], original[1]
            bridge.ALLOWED_EXTENSION_IDS, bridge.EXTRA_ORIGINS = original[2], original[3]


class ShutdownCleanupTests(unittest.IsolatedAsyncioTestCase):
    async def test_stream_and_websocket_cleanup_failures_do_not_skip_mcp_stop(self):
        stop_event = asyncio.Event()
        stream_started = asyncio.Event()

        class FakeWebsocketServer:
            def close(self, *, close_connections=False):
                pass

            async def wait_closed(self):
                raise RuntimeError("websocket cleanup failed")

        class FakeStreamRunner:
            async def cleanup(self):
                await asyncio.Event().wait()

        websocket_server = FakeWebsocketServer()
        stream_runner = FakeStreamRunner()

        async def start_stream(_hub):
            stream_started.set()
            return stream_runner

        async def idle_monitor(_bridge):
            await asyncio.Event().wait()

        stop_servers = AsyncMock()
        with patch.object(bridge, "load_settings", return_value=bridge.Settings(
            port=0,
            stream_port=0,
            allowed_extension_ids=frozenset(),
            extra_origins=(),
        )):
            with patch.object(bridge, "apply_settings"):
                with patch.object(bridge, "_serve_bridge", AsyncMock(return_value=websocket_server)):
                    with patch.object(bridge, "_start_stream_server", start_stream):
                        with patch.object(bridge, "STREAM_CLEANUP_TIMEOUT", 0.01):
                            with patch.object(bridge.Bridge, "start_servers", AsyncMock()):
                                with patch.object(bridge.Bridge, "stop_servers", stop_servers):
                                    with patch.object(bridge, "_monitor_servers", idle_monitor):
                                        task = asyncio.create_task(bridge.run(stop_event))
                                        await stream_started.wait()
                                        stop_event.set()
                                        await task

        stop_servers.assert_awaited_once()

    async def test_shutdown_cancels_clients_and_waits_for_websocket_before_mcp(self):
        order = []
        stop_event = asyncio.Event()
        stream_started = asyncio.Event()

        class FakeWebsocketServer:
            def close(self, *, close_connections=False):
                order.append(("close", close_connections))

            async def wait_closed(self):
                order.append(("wait_closed",))

        class FakeStreamRunner:
            async def cleanup(self):
                order.append(("stream_cleanup",))

        class FakeBridge:
            def __init__(self):
                self.hub = bridge.EventHub()

            async def start_servers(self):
                return None

            async def cancel_client_tasks(self):
                order.append(("cancel_clients",))

            async def stop_servers(self):
                order.append(("stop_mcp",))

        websocket_server = FakeWebsocketServer()
        stream_runner = FakeStreamRunner()

        async def start_stream(_hub):
            stream_started.set()
            return stream_runner

        async def idle_monitor(_bridge):
            await asyncio.Event().wait()

        with patch.object(bridge, "load_settings", return_value=bridge.Settings(
            port=0,
            stream_port=0,
            allowed_extension_ids=frozenset(),
            extra_origins=(),
        )):
            with patch.object(bridge, "apply_settings"):
                with patch.object(bridge, "Bridge", FakeBridge):
                    with patch.object(bridge, "_serve_bridge", AsyncMock(return_value=websocket_server)):
                        with patch.object(bridge, "_start_stream_server", start_stream):
                            with patch.object(bridge, "_monitor_servers", idle_monitor):
                                task = asyncio.create_task(bridge.run(stop_event))
                                await stream_started.wait()
                                stop_event.set()
                                await task

        self.assertEqual(order, [
            ("stream_cleanup",),
            ("cancel_clients",),
            ("close", True),
            ("wait_closed",),
            ("stop_mcp",),
        ])


class MCPEnvironmentTests(unittest.IsolatedAsyncioTestCase):
    async def test_mcp_child_inherits_bridge_environment_and_server_overrides(self):
        process = type("FakeProcess", (), {"pid": 123, "returncode": 0, "stdin": None})()
        server = bridge.MCPServer(
            "test",
            {"command": "fake-mcp", "args": [], "env": {"LUNA_SERVER_OVERRIDE": "config"}},
        )
        spawn = AsyncMock(return_value=process)
        with patch.dict(os.environ, {"LUNA_BRIDGE_ENV_TEST": "inherited"}, clear=False):
            with patch.object(bridge.asyncio, "create_subprocess_exec", spawn):
                with patch.object(server, "_request", AsyncMock(side_effect=[{}, {"tools": []}])):
                    with patch.object(server, "_notify", AsyncMock()):
                        with patch.object(server, "_read_stdout", AsyncMock()):
                            with patch.object(server, "_read_stderr", AsyncMock()):
                                self.assertTrue(await server.start())
            child_env = spawn.await_args.kwargs["env"]

        self.assertEqual(child_env["LUNA_BRIDGE_ENV_TEST"], "inherited")
        self.assertEqual(child_env["LUNA_SERVER_OVERRIDE"], "config")
        await server.stop()


class MCPStdoutReaderTests(unittest.IsolatedAsyncioTestCase):
    async def test_invalid_shapes_and_server_requests_do_not_complete_pending_future(self):
        class FakeReader:
            def __init__(self, lines):
                self.lines = iter(lines)

            async def read(self, _size):
                return next(self.lines, b"")

        server = bridge.MCPServer("test", {})
        future = asyncio.get_running_loop().create_future()
        server._pending[7] = future
        server.process = SimpleNamespace(
            stdout=FakeReader([
                b"[]\n",
                b'{"jsonrpc":"2.0","id":7,"method":"server/request"}\n',
                b'{"jsonrpc":"2.0","id":7,"result":{"ok":true}}\n',
            ]),
            returncode=None,
        )

        await server._read_stdout()

        self.assertEqual(future.result()["result"], {"ok": True})

    async def test_reader_exit_fails_pending_future_after_child_has_exited(self):
        class FakeReader:
            async def read(self, _size):
                return b""

        server = bridge.MCPServer("test", {})
        future = asyncio.get_running_loop().create_future()
        server._pending[8] = future
        server.process = SimpleNamespace(stdout=FakeReader(), returncode=1)

        await server._read_stdout()

        self.assertTrue(future.done())
        with self.assertRaisesRegex(RuntimeError, "MCP server disconnected"):
            future.result()


class MCPStdoutOversizeTests(unittest.IsolatedAsyncioTestCase):
    async def test_oversized_message_preserves_following_frame_and_other_future(self):
        class FakeReader:
            def __init__(self, data):
                self.data = data

            async def read(self, size):
                if self.data:
                    chunk, self.data = self.data[:size], self.data[size:]
                    return chunk
                await asyncio.Event().wait()

        oversized = b'{"id":1,"result":"' + b"x" * 40 + b'"}\n'
        next_response = b'{"jsonrpc":"2.0","id":2,"result":{"ok":true}}\n'
        server = bridge.MCPServer("test", {})
        first = asyncio.get_running_loop().create_future()
        second = asyncio.get_running_loop().create_future()
        server._pending.update({1: first, 2: second})
        server.process = SimpleNamespace(
            stdout=FakeReader(oversized + next_response),
            returncode=None,
        )

        with patch.object(bridge, "MCP_MAX_MESSAGE_BYTES", 50):
            with patch.object(bridge, "log"):
                reader_task = asyncio.create_task(server._read_stdout())
                self.assertEqual((await asyncio.wait_for(second, 1))["result"], {"ok": True})
                self.assertFalse(first.done())
                reader_task.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await reader_task

        with self.assertRaisesRegex(RuntimeError, "MCP server disconnected"):
            first.result()

    async def test_single_pending_request_gets_oversize_error(self):
        class FakeReader:
            def __init__(self, data):
                self.data = data

            async def read(self, size):
                chunk, self.data = self.data[:size], self.data[size:]
                return chunk

        server = bridge.MCPServer("test", {})
        future = asyncio.get_running_loop().create_future()
        server._pending[3] = future
        server.process = SimpleNamespace(
            stdout=FakeReader(b'{"id":3,"result":"' + b"x" * 40 + b'"}\n'),
            returncode=None,
        )

        with patch.object(bridge, "MCP_MAX_MESSAGE_BYTES", 50):
            with patch.object(bridge, "log"):
                await server._read_stdout()

        with self.assertRaisesRegex(RuntimeError, "response for request 3 was too large"):
            future.result()


class MCPStderrReaderTests(unittest.IsolatedAsyncioTestCase):
    async def test_stderr_reader_error_marks_server_unhealthy(self):
        class FakeReader:
            async def readline(self):
                raise ValueError("line exceeds stream limit")

        server = bridge.MCPServer("test", {})
        server.process = SimpleNamespace(returncode=None, stderr=FakeReader())
        with patch.object(bridge, "log") as log:
            server._stderr_task = asyncio.create_task(server._read_stderr())
            await server._stderr_task

        self.assertFalse(server.alive)
        self.assertIn("MCP stderr read failed: ValueError", server.error)
        log.assert_called_once()


class MCPWriteTimeoutTests(unittest.IsolatedAsyncioTestCase):
    async def test_stalled_pipe_drain_times_out_and_releases_write_lock(self):
        class FakeStdin:
            def write(self, _data):
                pass

            async def drain(self):
                await asyncio.Event().wait()

        server = bridge.MCPServer("test", {})
        server.process = SimpleNamespace(returncode=None, stdin=FakeStdin())
        with patch.object(bridge, "MCP_WRITE_TIMEOUT", 0.01):
            with self.assertRaises(asyncio.TimeoutError):
                await server._send({"jsonrpc": "2.0", "method": "ping"})

        self.assertFalse(server._write_lock.locked())


class MCPRequestCancellationTests(unittest.IsolatedAsyncioTestCase):
    async def test_timeout_and_disconnect_send_cancellation_notifications(self):
        class FakeStdin:
            def __init__(self):
                self.messages = []
                self.first_write = asyncio.Event()

            def write(self, data):
                self.messages.append(json.loads(data.decode("utf-8")))
                self.first_write.set()

            async def drain(self):
                return None

        stdin = FakeStdin()
        server = bridge.MCPServer("test", {})
        server.process = SimpleNamespace(returncode=None, stdin=stdin)
        with self.assertRaises(asyncio.TimeoutError):
            await server._request("tools/call", {}, timeout=0.01)

        self.assertEqual(stdin.messages[1]["method"], "notifications/cancelled")
        self.assertEqual(stdin.messages[1]["params"]["requestId"], 1)

        stdin.messages.clear()
        stdin.first_write.clear()
        request = asyncio.create_task(server._request("tools/call", {}, timeout=30))
        await stdin.first_write.wait()
        request.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await request
        self.assertEqual(stdin.messages[1]["method"], "notifications/cancelled")
        self.assertEqual(stdin.messages[1]["params"]["requestId"], 2)


class MCPToolResultNormalizationTests(unittest.IsolatedAsyncioTestCase):
    async def test_non_object_results_become_typed_text_blocks(self):
        server = bridge.MCPServer("test", {})
        server.process = SimpleNamespace(returncode=None)
        with patch.object(server, "_request", AsyncMock(side_effect=["plain", None])):
            string_result = await server.call_tool("echo", {}, timeout=1)
            null_result = await server.call_tool("echo", {}, timeout=1)

        self.assertEqual(
            string_result["content"],
            [{"type": "text", "text": "plain"}],
        )
        self.assertEqual(
            null_result["content"],
            [{"type": "text", "text": "null"}],
        )

    async def test_invalid_content_is_reported_instead_of_success_shaped(self):
        server = bridge.MCPServer("test", {})
        server.process = SimpleNamespace(returncode=None)
        with patch.object(server, "_request", AsyncMock(return_value={"content": None})):
            with self.assertRaisesRegex(RuntimeError, "invalid content; expected an array"):
                await server.call_tool("echo", {}, timeout=1)


class ToolReplayGuardTests(unittest.IsolatedAsyncioTestCase):
    def _server(self, server_id, read_only=True):
        annotations = {"readOnlyHint": True} if read_only else {}
        return SimpleNamespace(
            server_id=server_id,
            alive=True,
            tools=[{"name": "inspect", "annotations": annotations}],
            call_tool=AsyncMock(
                return_value={"content": [{"type": "text", "text": server_id}]}
            ),
        )

    async def test_only_read_only_tools_are_replayed(self):
        server = self._server("alpha")
        runtime = bridge.Bridge()
        runtime.servers["alpha"] = server
        websocket = object()
        with patch.object(runtime, "_send_client", AsyncMock()) as send:
            request = {
                "name": "alpha/inspect",
                "arguments": {},
                "turn": "conversation|turn",
            }
            await runtime._call_tool(websocket, {"id": 1, **request})
            await runtime._call_tool(websocket, {"id": 2, **request})

            side_effect_server = self._server("side-effect", read_only=False)
            runtime.servers["side-effect"] = side_effect_server
            request["name"] = "side-effect/inspect"
            await runtime._call_tool(websocket, {"id": 3, **request})
            await runtime._call_tool(websocket, {"id": 4, **request})

        server.call_tool.assert_awaited_once()
        self.assertTrue(send.await_args_list[1].args[1]["duplicate"])
        self.assertEqual(send.await_args_list[1].args[1]["id"], 2)
        self.assertEqual(side_effect_server.call_tool.await_count, 2)

    async def test_server_scope_is_part_of_read_only_replay_signature(self):
        alpha = self._server("alpha")
        beta = self._server("beta")
        runtime = bridge.Bridge()
        runtime.servers.update({"alpha": alpha, "beta": beta})
        websocket = object()
        with patch.object(runtime, "_send_client", AsyncMock()) as send:
            base = {
                "name": "inspect",
                "arguments": {},
                "turn": "conversation|turn",
            }
            await runtime._call_tool(websocket, {"id": 1, "server": "alpha", **base})
            await runtime._call_tool(websocket, {"id": 2, "server": "beta", **base})

        alpha.call_tool.assert_awaited_once()
        beta.call_tool.assert_awaited_once()
        self.assertEqual(send.await_args_list[1].args[1]["text"], "beta")

    async def test_rejected_server_call_does_not_clear_previous_cache(self):
        server = self._server("alpha")
        runtime = bridge.Bridge()
        runtime.servers["alpha"] = server
        websocket = object()
        with patch.object(runtime, "_send_client", AsyncMock()) as send:
            request = {
                "name": "alpha/inspect",
                "arguments": {},
                "turn": "conversation|turn",
            }
            await runtime._call_tool(websocket, {"id": 1, **request})
            await runtime._call_tool(
                websocket,
                {"id": 2, "server": "missing", **request},
            )
            await runtime._call_tool(websocket, {"id": 3, **request})

        server.call_tool.assert_awaited_once()
        self.assertEqual(send.await_args_list[1].args[1]["ok"], False)
        self.assertTrue(send.await_args_list[2].args[1]["duplicate"])

    async def test_duplicate_tool_names_report_ambiguity_but_allow_server_selection(self):
        alpha = self._server("alpha")
        beta = self._server("beta")
        runtime = bridge.Bridge()
        runtime.servers.update({"alpha": alpha, "beta": beta})
        websocket = object()
        with patch.object(runtime, "_send_client", AsyncMock()) as send:
            await runtime._call_tool(
                websocket,
                {"id": 1, "name": "inspect", "arguments": {}},
            )
            await runtime._call_tool(
                websocket,
                {
                    "id": 2,
                    "name": "inspect",
                    "server": "beta",
                    "arguments": {},
                },
            )

        alpha.call_tool.assert_not_awaited()
        beta.call_tool.assert_awaited_once()
        self.assertEqual(send.await_args_list[0].args[1]["kind"], "ambiguous_tool")
        self.assertIn("server", send.await_args_list[0].args[1]["error"])
        self.assertEqual(send.await_args_list[1].args[1]["text"], "beta")


class ToolTimeoutTests(unittest.IsolatedAsyncioTestCase):
    def _server(self):
        return SimpleNamespace(
            server_id="test",
            alive=True,
            tools=[{"name": "slow"}],
            call_tool=AsyncMock(
                return_value={"content": [{"type": "text", "text": "done"}]}
            ),
        )

    async def test_invalid_timeouts_are_reported_without_running_tool(self):
        server = self._server()
        runtime = bridge.Bridge()
        runtime.servers["test"] = server
        websocket = object()
        invalid_values = (True, False, float("nan"), float("inf"), 0, -1, "300000")
        with patch.object(runtime, "_send_client", AsyncMock()) as send:
            for request_id, timeout in enumerate(invalid_values, start=1):
                await runtime._call_tool(
                    websocket,
                    {
                        "id": request_id,
                        "name": "test/slow",
                        "arguments": {},
                        "timeout": timeout,
                    },
                )

        server.call_tool.assert_not_awaited()
        self.assertEqual(send.await_count, len(invalid_values))
        for call in send.await_args_list:
            self.assertIn("finite positive number", call.args[1]["error"])

    async def test_maximum_timeout_has_margin_over_child_script_deadline(self):
        server = self._server()
        runtime = bridge.Bridge()
        runtime.servers["test"] = server
        with patch.object(runtime, "_send_client", AsyncMock()):
            await runtime._call_tool(
                object(),
                {
                    "id": 1,
                    "name": "test/slow",
                    "arguments": {},
                    "timeout": 300_000,
                },
            )

        self.assertEqual(server.call_tool.await_args.args[2], 310)


class ToolBusyIdentityTests(unittest.IsolatedAsyncioTestCase):
    async def test_concurrent_clients_and_fallback_ids_keep_busy_entries_distinct(self):
        for request_id in (7, None):
            with self.subTest(request_id=request_id):
                runtime = bridge.Bridge()
                release = asyncio.Event()
                both_started = asyncio.Event()
                started = 0

                async def call_tool(_name, _arguments, _timeout):
                    nonlocal started
                    started += 1
                    if started == 2:
                        both_started.set()
                    await release.wait()
                    return {"content": [{"type": "text", "text": "done"}]}

                server = SimpleNamespace(
                    server_id="test",
                    alive=True,
                    tools=[{"name": "mutate"}],
                    call_tool=AsyncMock(side_effect=call_tool),
                )
                runtime.servers["test"] = server
                with patch.object(runtime, "_send_client", AsyncMock()):
                    request = {"id": request_id, "name": "test/mutate", "arguments": {}}
                    tasks = [
                        asyncio.create_task(runtime._call_tool(object(), request))
                        for _ in range(2)
                    ]
                    await asyncio.wait_for(both_started.wait(), 1)

                    status = runtime.hub.snapshot()
                    self.assertEqual(status["queue"], 2)
                    if request_id is None:
                        self.assertEqual(len({entry["id"] for entry in status["busy"]}), 2)
                    else:
                        self.assertEqual([entry["id"] for entry in status["busy"]], [7, 7])

                    release.set()
                    await asyncio.wait_for(asyncio.gather(*tasks), 1)
                    self.assertEqual(runtime.hub.snapshot()["queue"], 0)


class ToolDeliveryTests(unittest.IsolatedAsyncioTestCase):
    async def test_result_delivery_failure_does_not_change_successful_tool_outcome(self):
        runtime = bridge.Bridge()
        server = SimpleNamespace(
            server_id="test",
            alive=True,
            tools=[{"name": "read"}],
            call_tool=AsyncMock(
                return_value={"content": [{"type": "text", "text": "read ok"}]}
            ),
        )
        runtime.servers["test"] = server
        websocket = object()
        with patch.object(
            runtime,
            "_send_client",
            AsyncMock(side_effect=RuntimeError("socket closed")),
        ) as send:
            with patch.object(bridge, "log") as log:
                await runtime._call_tool(
                    websocket,
                    {"id": 1, "name": "test/read", "arguments": {}},
                )

        server.call_tool.assert_awaited_once()
        send.assert_awaited_once()
        status = runtime.hub.snapshot()
        self.assertEqual(status["queue"], 0)
        self.assertTrue(status["last_call"]["ok"])
        log.assert_called()

    async def test_offline_server_does_not_report_stale_startup_error(self):
        server = bridge.MCPServer("test", {})
        server.error = "old startup error"

        with self.assertRaisesRegex(RuntimeError, "test MCP server is offline"):
            await server.call_tool("read", {}, timeout=1)


class BridgeClientQueueTests(unittest.IsolatedAsyncioTestCase):
    async def test_pending_requests_are_bounded_and_progress_errors_are_silent(self):
        runtime = bridge.Bridge()
        disconnect = asyncio.Event()
        call_started = asyncio.Event()
        release_call = asyncio.Event()
        sent = []

        class FakeWebSocket:
            remote_address = None

            async def __aiter__(self):
                for request in (
                    {"type": "call_tool", "id": "active"},
                    {"type": "call_tool", "id": "overflow"},
                    {"type": "progress", "id": "progress"},
                ):
                    yield json.dumps(request)
                await disconnect.wait()

        async def send_client(_websocket, message):
            sent.append(message)

        async def handle_request(_websocket, request):
            if request["type"] == "call_tool":
                call_started.set()
                await release_call.wait()
            elif request["type"] == "progress":
                raise RuntimeError("progress processing failed")

        with (
            patch.object(bridge, "MAX_PENDING_REQUESTS_PER_CLIENT", 1),
            patch.object(runtime, "_send_client", side_effect=send_client),
            patch.object(runtime, "_handle_request", side_effect=handle_request),
        ):
            client_task = asyncio.create_task(runtime.handle_client(FakeWebSocket()))
            try:
                await asyncio.wait_for(call_started.wait(), timeout=1)
                overflow = next(message for message in sent if message.get("id") == "overflow")
                self.assertEqual(overflow["type"], "tool_result")
                self.assertFalse(overflow["ok"])
                self.assertEqual(overflow["kind"], "busy")
                self.assertFalse(any(message.get("id") == "progress" for message in sent))
            finally:
                release_call.set()
                disconnect.set()
                await asyncio.wait_for(client_task, timeout=1)

    async def test_client_progress_frames_are_rate_limited(self):
        runtime = bridge.Bridge()
        consumed = asyncio.Event()
        disconnect = asyncio.Event()

        class FakeWebSocket:
            remote_address = None

            async def send(self, _payload):
                return None

            async def __aiter__(self):
                for index in range(bridge.PROGRESS_RATE_CAPACITY + 1):
                    yield json.dumps({"type": "progress", "id": index, "message": "tick"})
                consumed.set()
                await disconnect.wait()

        client_task = asyncio.create_task(runtime.handle_client(FakeWebSocket()))
        try:
            await asyncio.wait_for(consumed.wait(), timeout=1)
            self.assertEqual(runtime.hub._seq, bridge.PROGRESS_RATE_CAPACITY)
        finally:
            disconnect.set()
            await asyncio.wait_for(client_task, timeout=1)

    async def test_shutdown_cancels_registered_client_handlers(self):
        runtime = bridge.Bridge()

        class FakeWebSocket:
            remote_address = None

            async def send(self, _payload):
                return None

            async def __aiter__(self):
                await asyncio.Event().wait()
                if False:
                    yield ""

        websocket = FakeWebSocket()
        client_task = asyncio.create_task(runtime.handle_client(websocket))
        try:
            for _ in range(20):
                if client_task in runtime._client_tasks:
                    break
                await asyncio.sleep(0)
            self.assertIn(client_task, runtime._client_tasks)
            await runtime.cancel_client_tasks()
            await asyncio.gather(client_task, return_exceptions=True)
            self.assertTrue(client_task.done())
            self.assertNotIn(client_task, runtime._client_tasks)
        finally:
            if not client_task.done():
                client_task.cancel()
                await asyncio.gather(client_task, return_exceptions=True)


class MCPServerLifecycleLockTests(unittest.IsolatedAsyncioTestCase):
    def _fake_process(self):
        class FakeStdin:
            def close(self):
                pass

        class FakeProcess:
            pid = 123
            returncode = None
            stdin = FakeStdin()

            async def wait(self):
                self.returncode = 0

            def terminate(self):
                self.returncode = 0

            def kill(self):
                self.returncode = -9

        return FakeProcess()

    async def test_stop_waits_until_start_initialization_finishes(self):
        process = self._fake_process()
        server = bridge.MCPServer("test", {"command": "fake-mcp", "args": []})
        entered = asyncio.Event()
        release = asyncio.Event()
        spawn = AsyncMock(return_value=process)

        async def request(method, _params, timeout=30):
            if method == "initialize":
                entered.set()
                await release.wait()
                return {}
            return {"tools": []}

        with patch.object(bridge.asyncio, "create_subprocess_exec", spawn):
            with patch.object(server, "_request", side_effect=request):
                with patch.object(server, "_notify", AsyncMock()):
                    with patch.object(server, "_read_stdout", AsyncMock()):
                        with patch.object(server, "_read_stderr", AsyncMock()):
                            start_task = asyncio.create_task(server.start())
                            await entered.wait()
                            stop_task = asyncio.create_task(server.stop())
                            await asyncio.sleep(0)
                            self.assertFalse(stop_task.done())
                            release.set()
                            self.assertTrue(await start_task)
                            await stop_task

        self.assertIsNone(server.process)
        self.assertEqual(process.returncode, 0)

    async def test_unexpected_start_exception_stops_spawned_child(self):
        process = self._fake_process()
        server = bridge.MCPServer("test", {"command": "fake-mcp", "args": []})
        with patch.object(bridge.asyncio, "create_subprocess_exec", AsyncMock(return_value=process)):
            with patch.object(server, "_request", AsyncMock(side_effect=KeyError("unexpected"))):
                with patch.object(server, "_read_stdout", AsyncMock()):
                    with patch.object(server, "_read_stderr", AsyncMock()):
                        self.assertFalse(await server.start())

        self.assertIsNone(server.process)
        self.assertEqual(process.returncode, 0)
        self.assertIn("unexpected", server.error)


class BridgeServerLifecycleTests(unittest.IsolatedAsyncioTestCase):
    async def test_server_fallback_logs_the_initial_bind_error(self):
        server = object()

        class FakeWebSockets:
            calls = 0

            async def serve(self, *_args, **_kwargs):
                self.calls += 1
                if self.calls == 1:
                    raise OSError("dual-stack bind failed")
                return server

        fake_websockets = FakeWebSockets()
        with patch.object(bridge, "websockets", fake_websockets), patch.object(
            bridge, "log"
        ) as log:
            result = await bridge._serve_bridge(
                SimpleNamespace(handle_client=lambda: None),
                port=12345,
            )

        self.assertIs(result, server)
        self.assertEqual(fake_websockets.calls, 2)
        self.assertIn("dual-stack bind failed", log.call_args.args[0])
        self.assertIn("retrying on 127.0.0.1", log.call_args.args[0])
    async def test_restart_waits_for_in_progress_server_start(self):
        instance = bridge.Bridge()
        entered = asyncio.Event()
        release = asyncio.Event()
        call_count = 0

        async def start_server(_server):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                entered.set()
                await release.wait()
            return True

        async def stop_server(_server):
            return None

        with patch.object(instance, "load_config", return_value={"test": {"command": "fake"}}):
            with patch.object(bridge.MCPServer, "start", start_server):
                with patch.object(bridge.MCPServer, "stop", stop_server):
                    with patch.object(instance, "broadcast", AsyncMock()):
                        with patch.object(instance, "_send_client", AsyncMock()):
                            start_task = asyncio.create_task(instance.start_servers())
                            await entered.wait()
                            restart_task = asyncio.create_task(
                                instance._handle_request(None, {"type": "restart_mcp", "id": 5})
                            )
                            await asyncio.sleep(0)
                            self.assertFalse(restart_task.done())
                            release.set()
                            await start_task
                            await restart_task

        self.assertEqual(call_count, 2)

    async def test_monitor_restart_uses_bridge_lifecycle_lock(self):
        instance = bridge.Bridge()
        started = asyncio.Event()
        original_sleep = asyncio.sleep
        sleep_calls = 0

        class FakeServer:
            server_id = "test"
            alive = False
            tools = []

            async def start(self):
                started.set()
                self.alive = True
                return True

        async def controlled_sleep(delay):
            nonlocal sleep_calls
            if delay == 5:
                sleep_calls += 1
                if sleep_calls > 1:
                    raise asyncio.CancelledError()
                await original_sleep(0)
            else:
                await original_sleep(delay)

        instance.servers = {"test": FakeServer()}
        await instance._server_lifecycle_lock.acquire()
        with patch.object(bridge.asyncio, "sleep", controlled_sleep):
            with patch.object(instance, "_rebuild_catalog"):
                with patch.object(instance, "_log_health"):
                    with patch.object(instance, "broadcast", AsyncMock()):
                        monitor = asyncio.create_task(bridge._monitor_servers(instance))
                        await original_sleep(0)
                        self.assertFalse(started.is_set())
                        instance._server_lifecycle_lock.release()
                        await asyncio.wait_for(started.wait(), timeout=1)
                        with self.assertRaises(asyncio.CancelledError):
                            await monitor

    async def test_restart_broadcasts_failure_for_unexpected_exception(self):
        instance = bridge.Bridge()
        send_client = AsyncMock()
        broadcast = AsyncMock()
        with patch.object(instance, "_stop_servers_unlocked", AsyncMock(side_effect=KeyError("boom"))):
            with patch.object(instance, "_send_client", send_client):
                with patch.object(instance, "broadcast", broadcast):
                    await instance._handle_request(None, {"type": "restart_mcp", "id": 6})

        self.assertFalse(send_client.await_args.args[1]["ok"])
        broadcast.assert_awaited_once()
        self.assertFalse(instance._server_lifecycle_lock.locked())

    async def test_monitor_timeout_does_not_terminate_future_iterations(self):
        instance = bridge.Bridge()
        original_sleep = asyncio.sleep
        sleep_calls = 0

        class FakeServer:
            server_id = "test"
            alive = False
            tools = []
            error = None

            async def start(self):
                self.alive = True
                return True

        async def controlled_sleep(delay):
            nonlocal sleep_calls
            if delay == 5:
                sleep_calls += 1
                if sleep_calls > 1:
                    raise asyncio.CancelledError()
                await original_sleep(0)
            else:
                await original_sleep(delay)

        async def hanging_broadcast(_message):
            await asyncio.Event().wait()

        instance.servers = {"test": FakeServer()}
        with patch.object(bridge.asyncio, "sleep", controlled_sleep):
            with patch.object(bridge, "MONITOR_BROADCAST_TIMEOUT", 0.01):
                with patch.object(instance, "broadcast", side_effect=hanging_broadcast) as broadcast:
                    monitor = asyncio.create_task(bridge._monitor_servers(instance))
                    with self.assertRaises(asyncio.CancelledError):
                        await asyncio.wait_for(monitor, timeout=1)

        broadcast.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
