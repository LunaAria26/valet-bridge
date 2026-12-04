import unittest
from unittest.mock import Mock, patch

import word_mcp


class InsertTableTests(unittest.TestCase):
    def setUp(self):
        self.app = Mock()
        self.doc = Mock()
        self.table = Mock()
        self.doc.Tables.Add.return_value = self.table
        self.table.Cell.side_effect = lambda row, col: self._cell(row, col)
        self.cells = {}
        self.columns = {}
        self.table.Columns.Item.side_effect = lambda index: self.columns.setdefault(index, Mock())
        self.app.CentimetersToPoints.side_effect = lambda value: value * 28.3464567

    def _cell(self, row, col):
        return self.cells.setdefault((row, col), Mock())

    def insert(self, *args, **kwargs):
        with patch.object(word_mcp, "_get_active_doc", return_value=(self.app, self.doc)):
            return word_mcp.insert_table(*args, **kwargs)

    def test_valid_data_is_stringified_and_header_and_widths_are_applied(self):
        result = self.insert(
            2,
            2,
            [["Name", 7], [None, True]],
            header_row=True,
            style="Custom Grid",
            col_widths_cm=[2.5, 3],
            autofit=False,
        )

        self.doc.Tables.Add.assert_called_once_with(self.doc.Content, 2, 2)
        self.assertEqual(self.cells[(1, 1)].Range.Text, "Name")
        self.assertEqual(self.cells[(1, 2)].Range.Text, "7")
        self.assertEqual(self.cells[(2, 1)].Range.Text, "")
        self.assertEqual(self.cells[(2, 2)].Range.Text, "True")
        self.assertEqual(self.table.Style, "Custom Grid")
        self.assertFalse(self.table.AllowAutoFit)
        self.assertEqual(self.table.Rows(1).Range.Font.Bold, -1)
        self.assertAlmostEqual(
            self.columns[1].Width,
            2.5 * 28.3464567,
        )
        self.assertEqual(result["rows"], 2)
        self.assertEqual(result["cols"], 2)

    def test_json_string_data_is_decoded(self):
        self.insert(1, 2, '[["A", "B"]]')
        self.assertEqual(self.cells[(1, 1)].Range.Text, "A")
        self.assertEqual(self.cells[(1, 2)].Range.Text, "B")

    def test_invalid_data_is_rejected_before_word_is_touched(self):
        invalid_inputs = [
            ("[", "valid JSON"),
            ({"not": "a table"}, "list of lists"),
            (["not a row"], "list of lists"),
            ([["only one"]], "exactly 2 cells"),
            ([["a", "b"], ["c", "d"]], "more rows than the table"),
            ([[{"nested": "value"}, "b"]], "scalar values"),
        ]
        for data, message in invalid_inputs:
            with self.subTest(data=data), patch.object(word_mcp, "_get_active_doc") as get_doc:
                with self.assertRaisesRegex(ValueError, message):
                    word_mcp.insert_table(1, 2, data)
                get_doc.assert_not_called()

    def test_invalid_dimensions_and_column_widths_are_rejected(self):
        invalid_calls = [
            ((0, 1), {}),
            ((1, 31), {}),
            ((True, 1), {}),
            ((1, 2), {"col_widths_cm": [1]}),
            ((1, 2), {"col_widths_cm": [1, float("inf")]}),
            ((1, 2), {"col_widths_cm": [1, True]}),
        ]
        for args, kwargs in invalid_calls:
            with self.subTest(args=args, kwargs=kwargs), patch.object(
                word_mcp, "_get_active_doc"
            ) as get_doc:
                with self.assertRaises(ValueError):
                    word_mcp.insert_table(*args, **kwargs)
                get_doc.assert_not_called()


class TableParagraphSafetyTests(unittest.TestCase):
    def setUp(self):
        self.app = Mock()
        self.doc = Mock()
        self.doc.Paragraphs.Count = 1
        self.paragraph = self.doc.Paragraphs.Item.return_value
        self.paragraph.Range.Start = 0
        self.paragraph.Range.End = 4
        self.paragraph.Range.Text = "text\r"
        self.paragraph.Range.Information.return_value = True
        self.word_app_patch = patch.object(
            word_mcp, "_get_active_doc", return_value=(self.app, self.doc)
        )
        self.word_app_patch.start()
        self.addCleanup(self.word_app_patch.stop)

    def test_read_paragraphs_marks_table_membership(self):
        result = word_mcp.read_paragraphs()
        self.assertTrue(result["paragraphs"][0]["in_table"])
        self.paragraph.Range.Information.assert_called_once_with(12)

    def test_edit_and_delete_refuse_table_paragraphs_by_default(self):
        with self.assertRaisesRegex(ValueError, "inside a table"):
            word_mcp.edit_paragraph(1, "replacement")
        self.paragraph.Range.Text = "text\r"
        with self.assertRaisesRegex(ValueError, "inside a table"):
            word_mcp.delete_paragraph(1)
        self.paragraph.Range.Delete.assert_not_called()

    def test_explicit_allow_table_flag_permits_edit_and_delete(self):
        self.assertEqual(word_mcp.edit_paragraph(1, "replacement", allow_table=True)["status"], "updated")
        self.paragraph.Range.Delete.reset_mock()
        self.assertEqual(word_mcp.delete_paragraph(1, allow_table=True)["status"], "deleted")
        self.paragraph.Range.Delete.assert_called_once_with()

    def test_allow_table_must_be_boolean(self):
        with self.assertRaisesRegex(ValueError, "boolean"):
            word_mcp.edit_paragraph(1, "replacement", allow_table="true")
        with self.assertRaisesRegex(ValueError, "boolean"):
            word_mcp.delete_paragraph(1, allow_table=1)


if __name__ == "__main__":
    unittest.main()
