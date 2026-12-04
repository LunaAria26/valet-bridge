import unittest
from unittest.mock import Mock, patch

import word_mcp


class ChooseDocumentTests(unittest.TestCase):
    def setUp(self):
        self.app = Mock()
        self.dialog = Mock()
        self.app.FileDialog.return_value = self.dialog

    def test_selected_file_is_opened_in_word(self):
        self.dialog.Show.return_value = -1
        self.dialog.SelectedItems.Count = 1
        self.dialog.SelectedItems.Item.return_value = r"C:\docs\report.docx"
        expected = {
            "status": "opened",
            "name": "report.docx",
            "full_name": r"C:\docs\report.docx",
        }

        with patch.object(word_mcp, "_get_word_app", return_value=self.app), patch.object(
            word_mcp, "open_document", return_value=expected
        ) as open_document:
            result = word_mcp.choose_document()

        self.app.FileDialog.assert_called_once_with(word_mcp.MSO_FILE_DIALOG_FILE_PICKER)
        self.assertEqual(self.dialog.Title, "Choose a Word document")
        self.assertFalse(self.dialog.AllowMultiSelect)
        self.dialog.Filters.Clear.assert_called_once_with()
        self.dialog.Filters.Add.assert_called_once_with(
            "Word documents", "*.doc;*.docx"
        )
        open_document.assert_called_once_with(r"C:\docs\report.docx")
        self.assertEqual(result, expected)

    def test_cancel_does_not_open_a_document(self):
        self.dialog.Show.return_value = 0

        with patch.object(word_mcp, "_get_word_app", return_value=self.app), patch.object(
            word_mcp, "open_document"
        ) as open_document:
            result = word_mcp.choose_document()

        open_document.assert_not_called()
        self.assertEqual(result["status"], "cancelled")
        self.assertIn("No Word document", result["message"])

    def test_tool_is_exposed_and_dispatches(self):
        tool = next(item for item in word_mcp.TOOLS if item["name"] == "choose_document")
        self.assertEqual(tool["inputSchema"]["required"], [])
        self.assertEqual(tool["inputSchema"]["properties"], {})

        expected = {"status": "cancelled", "message": "No Word document was selected."}
        with patch.object(word_mcp, "choose_document", return_value=expected) as choose:
            self.assertEqual(word_mcp.tool_dispatch("choose_document", {}), expected)
        choose.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
