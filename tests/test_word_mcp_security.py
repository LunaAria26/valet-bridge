import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import word_mcp


class WordFilePolicyTests(unittest.TestCase):
    def test_open_document_rejects_unsupported_extension_before_word_access(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.pdf"
            path.write_text("test", encoding="utf-8")
            with patch.object(word_mcp, "_get_word_app") as get_app:
                with self.assertRaisesRegex(ValueError, r"Only \.doc and \.docx"):
                    word_mcp.open_document(str(path))
            get_app.assert_not_called()

    def test_open_document_accepts_docx_extension_case_insensitively(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.DOCX"
            path.write_text("test", encoding="utf-8")
            app = Mock()
            doc = app.Documents.Open.return_value
            with patch.object(word_mcp, "_get_word_app", return_value=app):
                result = word_mcp.open_document(str(path))
            app.Documents.Open.assert_called_once_with(str(path.resolve()))
            doc.Activate.assert_called_once()
            self.assertEqual(result["status"], "opened")

    def test_save_as_rejects_existing_file_without_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "existing.docx"
            path.write_text("keep", encoding="utf-8")
            doc = Mock()
            with patch.object(word_mcp, "_get_active_doc", return_value=(Mock(), doc)):
                with self.assertRaisesRegex(FileExistsError, "overwrite=true"):
                    word_mcp.save_document(str(path))
            doc.SaveAs2.assert_not_called()

    def test_save_as_requires_supported_extension_before_calling_word(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.txt"
            with patch.object(word_mcp, "_get_active_doc") as get_doc:
                with self.assertRaisesRegex(ValueError, "only \\.doc, \\.docx, and \\.pdf"):
                    word_mcp.save_document(str(path))
            get_doc.assert_not_called()

    def test_save_as_pdf_uses_pdf_format_and_allows_explicit_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.pdf"
            path.write_text("old", encoding="utf-8")
            doc = Mock()
            with patch.object(word_mcp, "_get_active_doc", return_value=(Mock(), doc)):
                word_mcp.save_document(str(path), overwrite=True)
            doc.SaveAs2.assert_called_once_with(str(path.resolve()), 17)

    def test_save_as_word_formats_use_matching_word_file_format(self):
        for extension, file_format in ((".doc", 0), (".docx", 16)):
            with self.subTest(extension=extension), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / f"report{extension}"
                doc = Mock()
                with patch.object(word_mcp, "_get_active_doc", return_value=(Mock(), doc)):
                    word_mcp.save_document(str(path))
                doc.SaveAs2.assert_called_once_with(str(path.resolve()), file_format)

    def test_overwrite_requires_a_save_as_path(self):
        doc = Mock()
        with patch.object(word_mcp, "_get_active_doc", return_value=(Mock(), doc)):
            with self.assertRaisesRegex(ValueError, "only valid when a Save As path"):
                word_mcp.save_document(overwrite=True)
        doc.Save.assert_not_called()

    def test_save_tool_exposes_overwrite_and_forwards_it(self):
        tool = next(item for item in word_mcp.TOOLS if item["name"] == "save_document")
        self.assertEqual(tool["inputSchema"]["properties"]["overwrite"], {"type": "boolean"})
        with patch.object(word_mcp, "save_document", return_value={"status": "saved"}) as save:
            result = word_mcp.tool_dispatch(
                "save_document", {"path": "report.docx", "overwrite": True}
            )
        save.assert_called_once_with("report.docx", True)
        self.assertEqual(result, {"status": "saved"})
