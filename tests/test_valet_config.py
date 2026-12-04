import json
import tempfile
import unittest
from pathlib import Path

import valet_config as cfg


class ResolveCommandTests(unittest.TestCase):
    def test_absolute_path_unchanged(self):
        root = Path("C:/app")
        self.assertEqual(cfg.resolve_command("C:/tools/x.exe", root), "C:/tools/x.exe")

    def test_bare_interpreter_stays_on_path(self):
        root = Path("C:/app")
        self.assertEqual(cfg.resolve_command("python", root), "python")
        self.assertEqual(cfg.resolve_command("node", root), "node")

    def test_bare_filename_resolves_against_root(self):
        root = Path("C:/app")
        resolved = cfg.resolve_command("vscode_mcp.exe", root)
        self.assertTrue(resolved.replace("\\", "/").endswith("C:/app/vscode_mcp.exe"))


class ResolveArgsTests(unittest.TestCase):
    def test_flags_and_absolute_untouched(self):
        root = Path("C:/app")
        args = ["--flag", "C:/abs/x.py", "value"]
        self.assertEqual(cfg.resolve_args(args, root), args)

    def test_relative_script_resolves(self):
        root = Path("C:/app")
        resolved = cfg.resolve_args(["word_mcp.py"], root)
        self.assertTrue(resolved[0].replace("\\", "/").endswith("C:/app/word_mcp.py"))

    def test_non_file_arg_untouched(self):
        root = Path("C:/app")
        self.assertEqual(cfg.resolve_args(["somevalue"], root), ["somevalue"])


class ResolveServersTests(unittest.TestCase):
    def test_resolves_command_and_args(self):
        root = Path("C:/app")
        config = {
            "mcpServers": {
                "vscode": {"command": "vscode_mcp.exe", "args": []},
                "word": {"command": "python", "args": ["word_mcp.py"]},
            }
        }
        out = cfg.resolve_servers(config, root)["mcpServers"]
        self.assertTrue(out["vscode"]["command"].replace("\\", "/").endswith("C:/app/vscode_mcp.exe"))
        self.assertEqual(out["word"]["command"], "python")
        self.assertTrue(out["word"]["args"][0].replace("\\", "/").endswith("C:/app/word_mcp.py"))

    def test_absolute_config_unchanged(self):
        root = Path("C:/app")
        config = {"mcpServers": {"w": {"command": "C:/abs/word_mcp.py", "args": ["C:/abs/a.py"]}}}
        out = cfg.resolve_servers(config, root)["mcpServers"]
        self.assertEqual(out["w"]["command"], "C:/abs/word_mcp.py")
        self.assertEqual(out["w"]["args"], ["C:/abs/a.py"])


class EnsureConfigTests(unittest.TestCase):
    def test_existing_config_ok(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "config.json"
            p.write_text("{}", encoding="utf-8")
            ok, msg = cfg.ensure_config(p, Path(d) / "config.example.json")
        self.assertTrue(ok)
        self.assertIsNone(msg)

    def test_creates_from_example(self):
        with tempfile.TemporaryDirectory() as d:
            example = Path(d) / "config.example.json"
            example.write_text('{"mcpServers": {}}', encoding="utf-8")
            target = Path(d) / "config.json"
            ok, msg = cfg.ensure_config(target, example)
            self.assertTrue(ok)
            self.assertIn("created", msg)
            self.assertTrue(target.exists())

    def test_missing_both_reports_clear_error(self):
        with tempfile.TemporaryDirectory() as d:
            ok, msg = cfg.ensure_config(Path(d) / "config.json", Path(d) / "config.example.json")
        self.assertFalse(ok)
        self.assertIn("missing", msg)


class LoadConfigFileTests(unittest.TestCase):
    def test_missing_raises(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(FileNotFoundError):
                cfg.load_config_file(Path(d) / "config.json", Path(d))

    def test_reads_and_resolves(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "config.json"
            p.write_text(json.dumps({"mcpServers": {"x": {"command": "x.exe", "args": []}}}), encoding="utf-8")
            out = cfg.load_config_file(p, Path(d))["mcpServers"]["x"]
        self.assertTrue(out["command"].replace("\\", "/").endswith("x.exe"))


if __name__ == "__main__":
    unittest.main()
