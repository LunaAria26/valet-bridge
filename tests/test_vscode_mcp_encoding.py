import io
import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import vscode_mcp


class StdioEncodingTests(unittest.TestCase):
    def test_configures_stdin_as_utf8_before_decoding_non_ascii_content(self):
        stream = io.TextIOWrapper(io.BytesIO("café".encode("utf-8")), encoding="cp1252")
        with patch.object(vscode_mcp.sys, "stdin", stream):
            with patch.object(vscode_mcp.sys, "stdout", io.StringIO()):
                with patch.object(vscode_mcp.sys, "stderr", io.StringIO()):
                    vscode_mcp._configure_stdio()
                    self.assertEqual(stream.encoding.lower(), "utf-8")
                    self.assertEqual(stream.read(), "café")


class VscodeFileEncodingTests(unittest.TestCase):
    def test_write_file_preserves_lf_and_crlf(self):
        for newline in ("\n", "\r\n"):
            with self.subTest(newline=repr(newline)), tempfile.TemporaryDirectory() as directory:
                root = Path(directory).resolve()
                content = f"first{newline}second{newline}"
                with patch.object(vscode_mcp, "get_root", return_value=root):
                    vscode_mcp.write_file("sample.txt", content)
                self.assertEqual((root / "sample.txt").read_bytes(), content.encode("utf-8"))

    def test_write_file_replace_failure_preserves_original_and_cleans_temporary(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            target = root / "sample.txt"
            target.write_text("before", encoding="utf-8")
            with patch.object(vscode_mcp, "get_root", return_value=root):
                with patch.object(vscode_mcp.os, "replace", side_effect=OSError("replace failed")):
                    with self.assertRaisesRegex(OSError, "replace failed"):
                        vscode_mcp.write_file("sample.txt", "after")
            self.assertEqual(target.read_text(encoding="utf-8"), "before")
            self.assertEqual(list(root.glob(".sample.txt.*.tmp")), [])

    def test_edit_file_explains_line_ending_and_whitespace_mismatches(self):
        examples = (
            ("first\r\nsecond", "first\nsecond", "line-ending mismatch"),
            ("const value = 1;", "const  value = 1;", "whitespace mismatch"),
        )
        for content, old_text, hint in examples:
            with self.subTest(hint=hint), tempfile.TemporaryDirectory() as directory:
                root = Path(directory).resolve()
                (root / "sample.txt").write_bytes(content.encode("utf-8"))
                with patch.object(vscode_mcp, "get_root", return_value=root):
                    with self.assertRaisesRegex(ValueError, hint):
                        vscode_mcp.edit_file("sample.txt", old_text, "replacement")

    def test_edit_file_preserves_existing_mode(self):
        if os.name == "nt":
            self.skipTest("POSIX permission bits are not available on Windows")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            target = root / "sample.txt"
            target.write_text("before", encoding="utf-8")
            target.chmod(0o640)
            with patch.object(vscode_mcp, "get_root", return_value=root):
                vscode_mcp.edit_file("sample.txt", "before", "after")
            self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o640)

    def test_edit_file_preserves_lf_and_crlf(self):
        for newline in ("\n", "\r\n"):
            with self.subTest(newline=repr(newline)), tempfile.TemporaryDirectory() as directory:
                root = Path(directory).resolve()
                target = root / "sample.txt"
                target.write_bytes(f"first{newline}second{newline}".encode("utf-8"))
                with patch.object(vscode_mcp, "get_root", return_value=root):
                    vscode_mcp.edit_file("sample.txt", "second", "updated")
                self.assertEqual(
                    target.read_bytes(),
                    f"first{newline}updated{newline}".encode("utf-8"),
                )

    def test_apply_patch_preserves_lf_and_crlf(self):
        for newline in ("\n", "\r\n"):
            with self.subTest(newline=repr(newline)), tempfile.TemporaryDirectory() as directory:
                root = Path(directory).resolve()
                target = root / "sample.txt"
                target.write_bytes(f"first{newline}second{newline}".encode("utf-8"))
                with patch.object(vscode_mcp, "get_root", return_value=root):
                    vscode_mcp.apply_patch("sample.txt", [{
                        "old_text": "second",
                        "new_text": "updated",
                    }])
                self.assertEqual(
                    target.read_bytes(),
                    f"first{newline}updated{newline}".encode("utf-8"),
                )

    def test_apply_patch_edits_sequentially_and_writes_only_after_all_succeed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            target = root / "sample.txt"
            target.write_text("first", encoding="utf-8")
            with patch.object(vscode_mcp, "get_root", return_value=root):
                vscode_mcp.apply_patch("sample.txt", [
                    {"old_text": "first", "new_text": "middle"},
                    {"old_text": "middle", "new_text": "last"},
                ])
            self.assertEqual(target.read_text(encoding="utf-8"), "last")

            original = target.read_bytes()
            with patch.object(vscode_mcp, "get_root", return_value=root):
                with self.assertRaisesRegex(ValueError, "Edit 2"):
                    vscode_mcp.apply_patch("sample.txt", [
                        {"old_text": "last", "new_text": "changed"},
                        {"old_text": "missing", "new_text": "replacement"},
                    ])
            self.assertEqual(target.read_bytes(), original)

    def test_edit_operations_reject_non_utf8_without_modifying_file(self):
        for operation in ("edit_file", "apply_patch"):
            with self.subTest(operation=operation), tempfile.TemporaryDirectory() as directory:
                root = Path(directory).resolve()
                target = root / "binary.txt"
                original = b"valid prefix \xff invalid utf-8"
                target.write_bytes(original)
                with patch.object(vscode_mcp, "get_root", return_value=root):
                    with self.assertRaisesRegex(ValueError, "not valid UTF-8"):
                        if operation == "edit_file":
                            vscode_mcp.edit_file("binary.txt", "prefix", "replacement")
                        else:
                            vscode_mcp.apply_patch("binary.txt", [{
                                "old_text": "prefix",
                                "new_text": "replacement",
                            }])
                self.assertEqual(target.read_bytes(), original)


class WorkspaceBatchReadTests(unittest.TestCase):
    def test_read_files_returns_per_file_errors_and_continues(self):
        with tempfile.TemporaryDirectory() as directory:
                root = Path(directory).resolve()
                (root / "first.txt").write_text("first", encoding="utf-8")
                (root / "last.txt").write_text("last", encoding="utf-8")
                with patch.object(vscode_mcp, "get_root", return_value=root):
                    results = vscode_mcp.read_files(["first.txt", "missing.txt", "last.txt"])
        self.assertEqual(results[0], {"path": "first.txt", "content": "first"})
        self.assertEqual(results[1]["path"], "missing.txt")
        self.assertIn("error", results[1])
        self.assertEqual(results[2], {"path": "last.txt", "content": "last"})

    def test_read_files_enforces_combined_content_limit(self):
        with tempfile.TemporaryDirectory() as directory:
                root = Path(directory).resolve()
                (root / "first.txt").write_text("a" * 20, encoding="utf-8")
                (root / "second.txt").write_text("b" * 150, encoding="utf-8")
                (root / "later.txt").write_text("later", encoding="utf-8")
                with patch.object(vscode_mcp, "get_root", return_value=root):
                    with patch.object(vscode_mcp, "MAX_READ_FILES_TOTAL_CHARS", 100):
                        results = vscode_mcp.read_files(
                            ["first.txt", "second.txt", "later.txt"]
                        )
        self.assertEqual(len(results), 2)
        total_content = sum(len(item.get("content", "")) for item in results)
        self.assertLessEqual(total_content, 100)
        self.assertIn("[truncated:", results[1]["content"])


class WorkspaceWriteProtectionTests(unittest.TestCase):
    def test_write_operations_reject_git_metadata_paths_case_insensitively(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            git_file = root / ".git" / "config"
            git_file.parent.mkdir()
            git_file.write_text("existing", encoding="utf-8")
            operations = (
                lambda: vscode_mcp.create_file(".Git/new", "x"),
                lambda: vscode_mcp.write_file(".GIT/config", "x"),
                lambda: vscode_mcp.edit_file(".git/config", "existing", "x"),
                lambda: vscode_mcp.move_file(".git/config", "config"),
                lambda: vscode_mcp.move_file("config", ".git/moved"),
                lambda: vscode_mcp.copy_file("config", ".git/copied"),
                lambda: vscode_mcp.create_directory(".git/new-directory"),
                lambda: vscode_mcp.apply_patch(".git/config", [{
                    "old_text": "existing",
                    "new_text": "x",
                }]),
            )
            with patch.object(vscode_mcp, "get_root", return_value=root):
                for operation in operations:
                    with self.subTest(operation=operation):
                        with self.assertRaisesRegex(ValueError, "protected Git metadata"):
                            operation()
            self.assertEqual(git_file.read_text(encoding="utf-8"), "existing")


class WorkspaceSymlinkMutationTests(unittest.TestCase):
    def test_move_file_supports_case_only_rename(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / "name.txt").write_text("content", encoding="utf-8")
            with patch.object(vscode_mcp, "get_root", return_value=root):
                vscode_mcp.move_file("name.txt", "Name.txt")
            entries = list(root.iterdir())
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0].name, "Name.txt")
            self.assertEqual(entries[0].read_text(encoding="utf-8"), "content")

    def test_delete_and_move_operate_on_symlink_itself(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory).resolve()
            root = base / "workspace"
            outside = base / "outside.txt"
            root.mkdir()
            outside.write_text("external target", encoding="utf-8")
            delete_link = root / "delete-link"
            move_link = root / "move-link"
            delete_link.write_text("link placeholder", encoding="utf-8")
            move_link.write_text("link placeholder", encoding="utf-8")
            original_resolve = Path.resolve
            original_is_symlink = Path.is_symlink

            def simulated_resolve(path, strict=False):
                if path in {delete_link, move_link}:
                    return outside
                return original_resolve(path, strict=strict)

            def simulated_is_symlink(path):
                return path in {delete_link, move_link} or original_is_symlink(path)

            with patch.object(Path, "resolve", simulated_resolve), patch.object(
                Path, "is_symlink", simulated_is_symlink
            ), patch.object(vscode_mcp, "get_root", return_value=root):
                vscode_mcp.delete_file("delete-link")
                vscode_mcp.move_file("move-link", "moved-link")

            self.assertFalse(delete_link.exists())
            self.assertFalse(move_link.exists())
            self.assertEqual((root / "moved-link").read_text(encoding="utf-8"), "link placeholder")
            self.assertEqual(outside.read_text(encoding="utf-8"), "external target")

    def test_delete_protects_case_variant_git_metadata_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            protected = root / ".Git" / "config"
            protected.parent.mkdir()
            protected.write_text("keep", encoding="utf-8")

            with patch.object(vscode_mcp, "get_root", return_value=root):
                with self.assertRaisesRegex(ValueError, "protected"):
                    vscode_mcp.delete_file(".Git/config")

            self.assertEqual(protected.read_text(encoding="utf-8"), "keep")


if __name__ == "__main__":
    unittest.main()
