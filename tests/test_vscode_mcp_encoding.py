import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import vscode_mcp


class VscodeFileEncodingTests(unittest.TestCase):
    def test_write_file_preserves_lf_and_crlf(self):
        for newline in ("\n", "\r\n"):
            with self.subTest(newline=repr(newline)), tempfile.TemporaryDirectory() as directory:
                root = Path(directory).resolve()
                content = f"first{newline}second{newline}"
                with patch.object(vscode_mcp, "get_root", return_value=root):
                    vscode_mcp.write_file("sample.txt", content)
                self.assertEqual((root / "sample.txt").read_bytes(), content.encode("utf-8"))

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


if __name__ == "__main__":
    unittest.main()
