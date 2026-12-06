import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from urllib.error import URLError
from unittest.mock import Mock, patch

import vscode_mcp


class FindReferencesTests(unittest.TestCase):
    def test_finds_whole_word_references_with_locations(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / "src").mkdir()
            (root / "src" / "sample.js").write_text(
                "User UserModel user\nconst value = User;\n",
                encoding="utf-8",
            )
            (root / "src" / "sample.txt").write_text("User", encoding="utf-8")

            with patch.object(vscode_mcp, "get_root", return_value=root):
                matches = vscode_mcp.find_references(
                    "src",
                    "User",
                    file_pattern="*.js",
                    whole_word=True,
                )

        self.assertEqual(
            matches,
            [
                {
                    "path": "src/sample.js",
                    "line": 1,
                    "column": 1,
                    "match": "User",
                    "text": "User UserModel user",
                },
                {
                    "path": "src/sample.js",
                    "line": 2,
                    "column": 15,
                    "match": "User",
                    "text": "const value = User;",
                },
            ],
        )

    def test_supports_case_insensitive_substring_and_rejects_empty_symbol(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / "sample.py").write_text("userName = user\n", encoding="utf-8")

            with patch.object(vscode_mcp, "get_root", return_value=root):
                matches = vscode_mcp.find_references(
                    ".",
                    "USER",
                    case_sensitive=False,
                    whole_word=False,
                )
                with self.assertRaisesRegex(ValueError, "cannot be empty"):
                    vscode_mcp.find_references(".", " ")

        self.assertEqual([item["column"] for item in matches], [1, 12])

    def test_search_and_references_skip_symlinks_outside_workspace(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve() / "workspace"
            root.mkdir()
            (root / "linked-secret.txt").write_text("outside_secret", encoding="utf-8")
            linked_dir = root / "linked-dir"
            linked_dir.mkdir()
            (linked_dir / "secret.txt").write_text("outside_secret", encoding="utf-8")
            original_is_symlink = Path.is_symlink

            def mark_test_links(path):
                return original_is_symlink(path) or (
                    path.parent == root and path.name in {"linked-secret.txt", "linked-dir"}
                )

            with patch.object(Path, "is_symlink", mark_test_links):
                with patch.object(vscode_mcp, "get_root", return_value=root):
                    search = vscode_mcp.search_files(".", "outside_secret", case_sensitive=True)
                    references = vscode_mcp.find_references(".", "outside_secret")
                    files = vscode_mcp.find_files(".", "*")

        self.assertEqual(search, [])
        self.assertEqual(references, [])
        self.assertEqual(files, [])


class SearchFileLimitTests(unittest.TestCase):
    def test_search_and_references_skip_large_and_binary_files_with_warning(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / "normal.py").write_text("needle\n", encoding="utf-8")
            (root / "large.py").write_text("needle " + ("x" * 50), encoding="utf-8")
            (root / "binary.bin").write_bytes(b"needle\x00binary")

            with patch.object(vscode_mcp, "get_root", return_value=root):
                with patch.object(vscode_mcp, "MAX_SEARCH_FILE_BYTES", 32):
                    search = vscode_mcp.search_files(".", "needle", case_sensitive=True)
                    references = vscode_mcp.find_references(
                        ".", "needle", whole_word=False
                    )

        for results in (search, references):
            self.assertEqual([item["path"] for item in results if "path" in item], ["normal.py"])
            self.assertIn("1 too large, 1 binary", results[-1]["warning"])

    def test_list_tree_does_not_follow_symlink_dirs_and_includes_build_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            linked_dir = root / "linked-dir"
            linked_dir.mkdir()
            (linked_dir / "secret.txt").write_text("hidden", encoding="utf-8")
            for name in ("build", "dist"):
                output_dir = root / name
                output_dir.mkdir()
                (output_dir / "output.txt").write_text("output", encoding="utf-8")

            original_is_symlink = Path.is_symlink

            def mark_link(path):
                return path == linked_dir or original_is_symlink(path)

            with patch.object(Path, "is_symlink", mark_link):
                with patch.object(vscode_mcp, "get_root", return_value=root):
                    tree = vscode_mcp.list_tree(".")

        entries = {item["path"]: item["type"] for item in tree}
        self.assertEqual(entries["linked-dir"], "symlink")
        self.assertNotIn("linked-dir/secret.txt", entries)
        self.assertEqual(entries["build"], "directory")
        self.assertEqual(entries["dist"], "directory")
        self.assertIn("build/output.txt", entries)
        self.assertIn("dist/output.txt", entries)


class FileReadRangeTests(unittest.TestCase):
    def test_line_range_reads_past_read_file_limit_and_outline_warns(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            target = root / "large.py"
            target.write_text(
                ("x" * 100 + "\n") * 2001 + "def later_declaration():\n    pass\n",
                encoding="utf-8",
            )
            with patch.object(vscode_mcp, "get_root", return_value=root):
                lines = vscode_mcp.read_file_lines("large.py", 2001, 2001)
                outline = vscode_mcp.get_file_outline("large.py")

        self.assertEqual(lines, f"2001: {'x' * 100}")
        self.assertNotIn("[truncated]", lines)
        self.assertNotIn(
            "later_declaration",
            [entry.get("name") for entry in outline],
        )
        self.assertIn("warning", outline[-1])


class ProjectDiscoveryAndTestRunnerTests(unittest.TestCase):
    def test_project_info_finds_nested_manifests(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            nested = root / "apps" / "worker"
            nested.mkdir(parents=True)
            (nested / "package.json").write_text(
                json.dumps({"name": "worker", "scripts": {"test": "test-command"}}),
                encoding="utf-8",
            )
            (root / "pyproject.toml").write_text("[project]\n", encoding="utf-8")
            with patch.object(vscode_mcp, "get_root", return_value=root):
                info = vscode_mcp.get_project_info()

        manifests = {entry["path"] for entry in info["manifests"]}
        self.assertIn("pyproject.toml", manifests)
        self.assertIn("apps/worker/package.json", manifests)

    def test_run_tests_falls_back_to_pytest_without_package_test_script(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / "package.json").write_text(
                json.dumps({"scripts": {"build": "build-command"}}),
                encoding="utf-8",
            )
            (root / "pyproject.toml").write_text("[tool.pytest.ini_options]\n", encoding="utf-8")
            with patch.object(vscode_mcp, "get_root", return_value=root):
                with patch.object(vscode_mcp, "_run_process", return_value="pytest output") as run:
                    result = vscode_mcp.run_tests()

        self.assertEqual(result, "pytest output")
        run.assert_called_once_with([sys.executable, "-m", "pytest"], root, timeout=300)

    def test_run_tests_falls_back_to_dotnet_without_package_test_script(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / "package.json").write_text('{"scripts":{}}', encoding="utf-8")
            (root / "solution.sln").write_text("", encoding="utf-8")
            with patch.object(vscode_mcp, "get_root", return_value=root):
                with patch.object(vscode_mcp, "_run_process", return_value="dotnet output") as run:
                    result = vscode_mcp.run_tests()

        self.assertEqual(result, "dotnet output")
        run.assert_called_once_with(["dotnet", "test"], root, timeout=300)


class BridgeHealthToolTests(unittest.TestCase):
    def test_reads_summarized_health_from_local_status_endpoint(self):
        payload = {
            "version": "3.9.14",
            "active_clients": 1,
            "subscribers": 2,
            "queue": 1,
            "busy": [{"tool": "read_file"}],
            "last_call": {"tool": "read_file", "ok": True, "duration_ms": 42},
            "recent_error": {"tool": "git_status", "summary": "not a repository"},
        }
        response = io.BytesIO(json.dumps(payload).encode("utf-8"))

        with patch.dict("os.environ", {"ZS_BRIDGE_PORT": "18613"}, clear=False):
            with patch.object(vscode_mcp, "urlopen", return_value=response) as open_url:
                health = vscode_mcp.get_bridge_health()

        open_url.assert_called_once_with("http://127.0.0.1:18614/status", timeout=2)
        self.assertEqual(health, {
            "reachable": True,
            "version": "3.9.14",
            "active_clients": 1,
            "progress_subscribers": 2,
            "queued_calls": 1,
            "busy_calls": 1,
            "last_call": payload["last_call"],
            "recent_error": payload["recent_error"],
        })

    def test_workspace_tools_remain_listed_without_an_active_workspace(self):
        messages = []
        stderr = io.StringIO()
        with patch.object(vscode_mcp, "_vscode_active_folder", return_value=None):
            with patch.object(sys, "stderr", stderr):
                with patch.object(vscode_mcp, "send_message", side_effect=messages.append):
                    vscode_mcp.handle_request({"method": "tools/list", "id": 7})

        self.assertEqual(
            [tool["name"] for tool in messages[0]["result"]["tools"]],
            [tool["name"] for tool in vscode_mcp.TOOLS],
        )
        self.assertIn("get_workspace_info can report the reason", stderr.getvalue())

    def test_workspace_info_returns_explicit_no_folder_status(self):
        with patch.object(vscode_mcp, "_vscode_active_folder", return_value=None):
            with patch.object(vscode_mcp, "_ROOT_DISCOVERY_ERROR", "no_folder"):
                info = vscode_mcp.get_workspace_info()

        self.assertEqual(info["workspace_error"], "no_folder")
        self.assertIsNone(info["path"])


    def test_unavailable_or_stale_endpoint_is_reported_explicitly(self):
        with patch.object(vscode_mcp, "urlopen", side_effect=URLError("connection refused")):
            with self.assertRaisesRegex(RuntimeError, "endpoint unavailable"):
                vscode_mcp.get_bridge_health()

        stale_status = io.BytesIO(json.dumps({
            "version": "3.9.14",
            "queue": 0,
            "busy": [],
            "subscribers": 0,
        }).encode("utf-8"))
        with patch.object(vscode_mcp, "urlopen", return_value=stale_status):
            with self.assertRaisesRegex(RuntimeError, "invalid active_clients"):
                vscode_mcp.get_bridge_health()


class WorkspaceDiscoveryTests(unittest.TestCase):
    def test_invalid_environment_warns_and_retries_discovery(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            stderr = io.StringIO()
            with patch.dict(vscode_mcp.os.environ, {"ZS_WORKSPACE": "missing"}, clear=True):
                with patch.object(vscode_mcp, "_ROOT_CACHE", None):
                    with patch.object(vscode_mcp, "_ROOT_CACHE_EXPIRES_AT", 0):
                        with patch.object(vscode_mcp.time, "monotonic", return_value=100):
                            with patch.object(
                                vscode_mcp,
                                "_discover_vscode_active_folder",
                                side_effect=[None, root],
                            ) as discover:
                                with patch.object(sys, "stderr", stderr):
                                    active = vscode_mcp._vscode_active_folder()

        self.assertEqual(active, root)
        self.assertEqual(discover.call_count, 2)
        self.assertIn("Ignoring ZS_WORKSPACE", stderr.getvalue())

    def test_recent_valid_root_is_cached(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            with patch.dict(vscode_mcp.os.environ, {}, clear=True):
                with patch.object(vscode_mcp, "_ROOT_CACHE", root):
                    with patch.object(vscode_mcp, "_ROOT_CACHE_EXPIRES_AT", 110):
                        with patch.object(vscode_mcp.time, "monotonic", return_value=100):
                            with patch.object(
                                vscode_mcp, "_discover_vscode_active_folder"
                            ) as discover:
                                self.assertEqual(vscode_mcp._vscode_active_folder(), root)

        discover.assert_not_called()

    def test_windows_process_detection_matches_executable_names_exactly(self):
        with patch.object(vscode_mcp.sys, "platform", "win32"):
            with patch.object(vscode_mcp, "_vscode_storage_paths", return_value=[]) as paths:
                with patch.object(
                    vscode_mcp.subprocess,
                    "run",
                    return_value=SimpleNamespace(
                        returncode=0,
                        stdout='"NotCode.exe","1234","Console","1","1,234 K"\n',
                    ),
                ):
                    self.assertIsNone(vscode_mcp._discover_vscode_active_folder())
                paths.assert_not_called()

                with patch.object(
                    vscode_mcp.subprocess,
                    "run",
                    return_value=SimpleNamespace(
                        returncode=0,
                        stdout='"Code - Insiders.exe","1234","Console","1","1,234 K"\n',
                    ),
                ):
                    self.assertIsNone(vscode_mcp._discover_vscode_active_folder())
                paths.assert_called_once_with()

                paths.reset_mock()
                with patch.object(
                    vscode_mcp.subprocess,
                    "run",
                    return_value=SimpleNamespace(
                        returncode=0,
                        stdout='"Code - OSS.exe","1234","Console","1","1,234 K"\n',
                    ),
                ):
                    self.assertIsNone(vscode_mcp._discover_vscode_active_folder())
                paths.assert_called_once_with()

    def test_remote_storage_uri_reports_unsupported_workspace(self):
        with tempfile.TemporaryDirectory() as directory:
            storage = Path(directory) / "storage.json"
            storage.write_text(json.dumps({
                "windowsState": {
                    "lastActiveWindow": {
                        "folder": "vscode-remote://wsl+Ubuntu/home/user/project",
                    },
                },
            }), encoding="utf-8")
            with patch.object(vscode_mcp.sys, "platform", "linux"):
                with patch.object(vscode_mcp, "_vscode_storage_paths", return_value=[storage]):
                    self.assertIsNone(vscode_mcp._discover_vscode_active_folder())
                    self.assertEqual(vscode_mcp._ROOT_DISCOVERY_ERROR, "remote_unsupported")

    def test_local_file_uri_is_discovered_from_storage(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory) / "workspace"
            workspace.mkdir()
            storage = Path(directory) / "storage.json"
            storage.write_text(json.dumps({
                "windowsState": {
                    "lastActiveWindow": {"folder": workspace.as_uri()},
                },
            }), encoding="utf-8")
            with patch.object(vscode_mcp.sys, "platform", "linux"):
                with patch.object(vscode_mcp, "_vscode_storage_paths", return_value=[storage]):
                    self.assertEqual(
                        vscode_mcp._discover_vscode_active_folder(),
                        workspace.resolve(),
                    )

    def test_local_open_window_takes_precedence_over_remote_last_window(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory) / "workspace"
            workspace.mkdir()
            storage = Path(directory) / "storage.json"
            storage.write_text(json.dumps({
                "windowsState": {
                    "lastActiveWindow": {
                        "folder": "vscode-remote://wsl+Ubuntu/home/user/project",
                    },
                    "openedWindows": [{"folder": workspace.as_uri()}],
                },
            }), encoding="utf-8")
            with patch.object(vscode_mcp.sys, "platform", "linux"):
                with patch.object(vscode_mcp, "_vscode_storage_paths", return_value=[storage]):
                    self.assertEqual(
                        vscode_mcp._discover_vscode_active_folder(),
                        workspace.resolve(),
                    )


class ToolDescriptionTests(unittest.TestCase):
    def test_read_file_lines_description_states_1000_line_limit(self):
        tool = next(tool for tool in vscode_mcp.TOOLS if tool["name"] == "read_file_lines")

        self.assertIn("1000", tool["description"])

    def test_run_command_discloses_unrestricted_windows_shell_behavior(self):
        tool = next(tool for tool in vscode_mcp.TOOLS if tool["name"] == "run_command")

        self.assertIn("unrestricted", tool["description"])
        self.assertIn("cmd.exe /c", tool["description"])
        self.assertIn("interprets shell syntax", tool["description"])

    def test_project_script_description_does_not_claim_scripts_are_safe(self):
        tool = next(tool for tool in vscode_mcp.TOOLS if tool["name"] == "run_project_script")

        self.assertIn("package.json script", tool["description"])
        self.assertIn("may execute arbitrary code", tool["description"])
        self.assertNotIn("safe script", tool["description"])

    def test_workspace_info_description_matches_its_git_boolean(self):
        tool = next(tool for tool in vscode_mcp.TOOLS if tool["name"] == "get_workspace_info")
        self.assertIn("whether it is a Git repository", tool["description"])
        self.assertNotIn("Git status", tool["description"])


class ToolArgumentValidationTests(unittest.TestCase):
    def test_missing_and_mistyped_tool_parameters_are_reported(self):
        with self.assertRaisesRegex(ValueError, "Missing required parameter.*command"):
            vscode_mcp.tool_dispatch("run_command", {})
        with self.assertRaisesRegex(ValueError, "Parameter 'args' must be array"):
            vscode_mcp.tool_dispatch(
                "run_command",
                {"command": "echo hi", "args": "not-an-array"},
            )
        with self.assertRaisesRegex(ValueError, "Parameter 'max_depth' must be integer"):
            vscode_mcp.tool_dispatch("list_tree", {"max_depth": "3"})
        with self.assertRaisesRegex(ValueError, "Tool arguments must be an object"):
            vscode_mcp.tool_dispatch("read_file", [])

    def test_tools_call_rejects_non_object_params_with_invalid_params_error(self):
        messages = []
        with patch.object(vscode_mcp, "send_message", side_effect=messages.append):
            vscode_mcp.handle_request({"method": "tools/call", "id": 9, "params": []})

        self.assertEqual(messages[0]["error"]["code"], -32602)
        self.assertIn("expected an object", messages[0]["error"]["message"])


class ProcessExecutionTests(unittest.TestCase):
    def test_run_process_does_not_inherit_mcp_protocol_stdin(self):
        process = SimpleNamespace(returncode=0)
        process.communicate = Mock(return_value=("ok", ""))
        with patch.object(vscode_mcp.subprocess, "Popen", return_value=process) as popen:
            output = vscode_mcp._run_process(["tool"], Path("."), timeout=5)

        self.assertEqual(output, "stdout:\nok")
        self.assertIs(popen.call_args.kwargs["stdin"], vscode_mcp.subprocess.DEVNULL)

    def test_command_error_includes_labeled_stdout_and_stderr(self):
        process = SimpleNamespace(returncode=1)
        process.communicate = Mock(return_value=("compiler output", "diagnostic detail"))
        with patch.object(vscode_mcp.subprocess, "Popen", return_value=process):
            with self.assertRaises(RuntimeError) as raised:
                vscode_mcp._run_process(["tool"], Path("."), timeout=5)

        message = str(raised.exception)
        self.assertIn("stdout:\ncompiler output", message)
        self.assertIn("stderr:\ndiagnostic detail", message)

    def test_windows_timeout_terminates_process_tree_and_reaps_parent(self):
        process = SimpleNamespace(pid=1234, returncode=None)
        process.communicate = Mock(
            side_effect=[
                vscode_mcp.subprocess.TimeoutExpired(["tool"], 1),
                ("", ""),
            ]
        )
        taskkill = SimpleNamespace(returncode=0, stderr="")
        with patch.object(vscode_mcp.subprocess, "Popen", return_value=process):
            with patch.object(vscode_mcp.subprocess, "run", return_value=taskkill) as run:
                with patch.object(vscode_mcp.os, "name", "nt"):
                    with self.assertRaises(vscode_mcp.subprocess.TimeoutExpired):
                        vscode_mcp._run_process(["tool"], Path("."), timeout=1)

        self.assertEqual(run.call_args.args[0], ["taskkill", "/PID", "1234", "/T", "/F"])


class StdioRequestIsolationTests(unittest.TestCase):
    def test_request_error_is_reported_and_next_request_is_handled(self):
        requests = "\n".join((
            json.dumps({"method": "tools/list", "id": 1}),
            json.dumps({"method": "ping", "id": 2}),
        ))
        messages = []
        stderr = io.StringIO()
        with patch.object(sys, "stdin", io.StringIO(requests)):
            with patch.object(sys, "stderr", stderr):
                with patch.object(vscode_mcp, "send_message", side_effect=messages.append):
                    with patch.object(vscode_mcp, "_vscode_active_folder", side_effect=RuntimeError("transient")):
                        vscode_mcp.serve_stdio()

        self.assertEqual([message["id"] for message in messages], [1, 2])
        self.assertEqual(messages[0]["error"]["message"], "transient")
        self.assertIn("request failed", stderr.getvalue())


class MCPNotificationTests(unittest.TestCase):
    def test_unknown_notifications_are_ignored_without_response(self):
        messages = []
        with patch.object(vscode_mcp, "send_message", side_effect=messages.append):
            vscode_mcp.handle_request({"method": "notifications/initialized"})
            vscode_mcp.handle_request({"method": "notifications/cancelled"})

        self.assertEqual(messages, [])


if __name__ == "__main__":
    unittest.main()
