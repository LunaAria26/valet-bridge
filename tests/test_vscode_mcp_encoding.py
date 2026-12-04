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


if __name__ == "__main__":
    unittest.main()
