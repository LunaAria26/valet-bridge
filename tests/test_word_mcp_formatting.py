import unittest
from unittest.mock import Mock, patch

import word_mcp
import word_presets


class WordFormattingTests(unittest.TestCase):
    def setUp(self):
        self.app = Mock()
        self.app.CentimetersToPoints.side_effect = lambda value: value * 28.3464567
        self.doc = Mock()
        self.doc.Name = "Report.docx"
        self.doc.Sections.Count = 1
        self.styles = {}
        self.doc.Styles.side_effect = lambda style_id: self.styles.setdefault(style_id, Mock())
        self.section = self.doc.Sections.Item.return_value
        self.doc.TablesOfContents.Count = 0
        for side in ("Footers", "Headers"):
            collection = getattr(self.section, side)
            collection.Item.return_value.PageNumbers.Count = 0
        for style_id in set(word_mcp.STYLE_IDS.values()):
            style = self.doc.Styles(style_id)
            style.Font.Name = "Calibri"
            style.Font.Size = 11
            style.Font.Bold = 0
            style.Font.Italic = 0
            style.LanguageID = word_presets.WD_LANGUAGE_ENGLISH_US
            style.ParagraphFormat.Alignment = 0
            style.ParagraphFormat.LineSpacingRule = 0
            style.ParagraphFormat.LineSpacing = 12
            style.ParagraphFormat.FirstLineIndent = 0
            style.ParagraphFormat.LeftIndent = 0
            style.ParagraphFormat.SpaceBefore = 0
            style.ParagraphFormat.SpaceAfter = 0
        self.word_app_patch = patch.object(
            word_mcp, "_get_active_doc", return_value=(self.app, self.doc)
        )
        self.word_app_patch.start()
        self.addCleanup(self.word_app_patch.stop)

    def test_academic_id_preserves_existing_margins_until_set_later(self):
        page = self.section.PageSetup
        page.TopMargin = 72
        page.RightMargin = 80
        page.BottomMargin = 90
        page.LeftMargin = 100

        result = word_mcp.apply_report_template("academic_id")

        self.assertIsNone(result["margins_cm"])
        self.assertTrue(result["margins_preserved"])
        self.assertEqual(page.PaperSize, word_presets.WD_PAPER_A4)
        self.assertEqual(page.Orientation, word_presets.WD_ORIENT_PORTRAIT)
        self.assertEqual(
            (page.TopMargin, page.RightMargin, page.BottomMargin, page.LeftMargin),
            (72, 80, 90, 100),
        )
        normal = self.styles[word_presets.WD_STYLE_NORMAL]
        self.assertEqual(normal.Font.Name, "Times New Roman")
        self.assertEqual(normal.ParagraphFormat.Alignment, word_presets.WD_ALIGN_JUSTIFY)

    def test_apply_report_template_identifies_the_style_when_com_fails(self):
        with patch.object(
            word_mcp,
            "_apply_style_definition",
            side_effect=RuntimeError("COM failure"),
        ):
            with self.assertRaisesRegex(
                RuntimeError,
                r"Failed to apply academic_id style ID -1: COM failure",
            ):
                word_mcp.apply_report_template("academic_id")

    def test_fractional_spacing_uses_word_line_unit_and_named_rules_stay_unchanged(self):
        self.assertEqual(
            word_mcp._line_spacing_value(1),
            (word_presets.WD_LINE_SINGLE, None),
        )
        self.assertEqual(
            word_mcp._line_spacing_value(1.5),
            (word_presets.WD_LINE_ONE_AND_HALF, None),
        )
        self.assertEqual(
            word_mcp._line_spacing_value(2),
            (word_presets.WD_LINE_DOUBLE, None),
        )
        rule, points = word_mcp._line_spacing_value(1.15)
        self.assertEqual(rule, word_presets.WD_LINE_MULTIPLE)
        self.assertAlmostEqual(points, 13.8)
        self.assertAlmostEqual(word_mcp._line_spacing_value(0.5)[1], 6)
        self.assertAlmostEqual(word_mcp._line_spacing_value(5)[1], 60)
        for value in (0.49, 5.01):
            with self.subTest(value=value), self.assertRaises(ValueError):
                word_mcp._line_spacing_value(value)

    def test_business_preset_uses_correct_multiple_spacing(self):
        word_mcp.apply_report_template("business")

        normal = self.styles[word_presets.WD_STYLE_NORMAL]
        self.assertEqual(
            normal.ParagraphFormat.LineSpacingRule,
            word_presets.WD_LINE_MULTIPLE,
        )
        self.assertAlmostEqual(normal.ParagraphFormat.LineSpacing, 13.8)

    def test_academic_en_applies_verified_ids_and_named_margins(self):
        result = word_mcp.apply_report_template("academic_en", paper="Letter")

        self.assertEqual(result["paper"], "Letter")
        self.assertEqual(self.section.PageSetup.PaperSize, word_presets.WD_PAPER_LETTER)
        self.assertEqual(self.section.PageSetup.Orientation, word_presets.WD_ORIENT_PORTRAIT)
        self.assertAlmostEqual(self.section.PageSetup.LeftMargin, 72.0)
        normal = self.styles[word_presets.WD_STYLE_NORMAL]
        self.assertEqual(normal.Font.Name, "Times New Roman")
        self.assertEqual(normal.Font.Size, 12)
        self.assertEqual(normal.Font.Color, word_presets.WD_COLOR_AUTOMATIC)
        self.assertEqual(normal.ParagraphFormat.LineSpacingRule, word_presets.WD_LINE_DOUBLE)
        self.assertEqual(normal.LanguageID, word_presets.WD_LANGUAGE_ENGLISH_US)

    def test_academic_id_custom_margins_apply_heading_and_page_number_settings(self):
        margins = {"top": 3, "right": 3, "bottom": 3, "left": 4}
        result = word_mcp.apply_report_template("academic_id", margins_cm=margins)

        self.assertEqual(result["margins_cm"], {"top": 3.0, "right": 3.0, "bottom": 3.0, "left": 4.0})
        self.assertFalse(result["margins_preserved"])
        heading = self.styles[word_presets.WD_STYLE_HEADING_1]
        self.assertEqual(heading.ParagraphFormat.Alignment, word_presets.WD_ALIGN_CENTER)
        self.assertEqual(heading.Font.AllCaps, True)
        self.assertEqual(heading.ParagraphFormat.FirstLineIndent, 0)
        self.assertEqual(self.section.Footers.Item(1).PageNumbers.Add.call_args.args, (1, True))
        self.assertEqual(
            self.section.Footers.Item(1).PageNumbers.StartingNumber,
            1,
        )

    def test_page_setup_rejects_bad_margin_shape_before_word_access(self):
        with patch.object(word_mcp, "_get_active_doc") as get_doc:
            with self.assertRaisesRegex(ValueError, "exactly top, right, bottom, and left"):
                word_mcp.set_page_setup("A4", "portrait", [2.54, 2.54, 2.54, 2.54])
        get_doc.assert_not_called()

    def test_configure_style_uses_builtin_style_id_and_validates_values(self):
        result = word_mcp.configure_style(
            "Heading 2",
            font_name="Arial",
            font_size=14,
            bold=True,
            align="left",
            line_spacing=1.5,
            first_line_indent_cm=0,
        )

        self.assertEqual(result["style_id"], word_presets.WD_STYLE_HEADING_2)
        style = self.styles[word_presets.WD_STYLE_HEADING_2]
        self.assertEqual(style.Font.Name, "Arial")
        self.assertEqual(style.Font.Size, 14)
        self.assertEqual(style.Font.Bold, -1)
        self.assertEqual(style.ParagraphFormat.LineSpacingRule, word_presets.WD_LINE_ONE_AND_HALF)
        with self.assertRaisesRegex(ValueError, "Unsupported built-in Word style"):
            word_mcp.configure_style("Tajuk 2")

    def test_page_number_is_added_without_selection(self):
        result = word_mcp.insert_page_number(position="header", align="right", start_at=4)
        header = self.section.Headers.Item(1)
        header.PageNumbers.Add.assert_called_once_with(2, True)
        self.assertEqual(header.PageNumbers.StartingNumber, 4)
        self.assertEqual(result["position"], "header")

    def test_toc_levels_are_validated_and_added_at_document_end(self):
        with self.assertRaisesRegex(ValueError, "1 <= upper_level"):
            word_mcp.insert_toc(3, 2)
        result = word_mcp.insert_toc(1, 3)
        self.doc.TablesOfContents.Add.assert_called_once()
        self.assertEqual(result["lower_level"], 3)

    def test_page_break_and_field_updates_use_document_ranges(self):
        self.doc.TablesOfContents.Count = 1
        self.doc.Fields.Update.return_value = 2
        self.doc.TablesOfContents.Item.return_value.Update.return_value = None

        self.assertEqual(word_mcp.insert_page_break()["status"], "page_break_inserted")
        self.doc.Content.InsertBreak.assert_called_once_with(word_presets.WD_PAGE_BREAK)
        result = word_mcp.update_fields()
        self.assertEqual(result["fields_updated"], 2)
        self.assertEqual(result["tables_of_contents_updated"], 1)

    def test_get_document_format_returns_sections_and_style_values(self):
        page = self.section.PageSetup
        page.PaperSize = word_presets.WD_PAPER_A4
        page.Orientation = word_presets.WD_ORIENT_LANDSCAPE
        page.TopMargin = page.RightMargin = page.BottomMargin = page.LeftMargin = 72
        normal = self.styles[word_presets.WD_STYLE_NORMAL]
        normal.Font.Name = "Times New Roman"
        normal.Font.Size = 12
        normal.Font.Bold = 0
        normal.Font.Italic = 0
        normal.LanguageID = word_presets.WD_LANGUAGE_INDONESIAN
        normal.ParagraphFormat.Alignment = word_presets.WD_ALIGN_JUSTIFY
        normal.ParagraphFormat.LineSpacingRule = word_presets.WD_LINE_ONE_AND_HALF
        normal.ParagraphFormat.LineSpacing = 18
        normal.ParagraphFormat.FirstLineIndent = 35
        normal.ParagraphFormat.LeftIndent = 0
        normal.ParagraphFormat.SpaceBefore = normal.ParagraphFormat.SpaceAfter = 0

        result = word_mcp.get_document_format()

        self.assertEqual(result["section_count"], 1)
        self.assertEqual(result["sections"][0]["orientation"], "landscape")
        self.assertEqual(result["styles"][0]["language_id"], word_presets.WD_LANGUAGE_INDONESIAN)
        self.assertEqual(result["styles"][0]["alignment"], word_presets.WD_ALIGN_JUSTIFY)


class AppendBlocksTests(unittest.TestCase):
    def setUp(self):
        self.app = Mock()
        self.doc = Mock()
        self.doc.Name = "Report.docx"
        self.doc.Content.Text = "\r"
        self.table = self.doc.Tables.Add.return_value
        self.app.Visible = False
        self.word_app_patch = patch.object(
            word_mcp, "_get_active_doc", return_value=(self.app, self.doc)
        )
        self.word_app_patch.start()
        self.addCleanup(self.word_app_patch.stop)

    def test_blocks_are_prevalidated_before_word_is_opened(self):
        invalid_batches = [
            [],
            [{"type": "paragraph", "text": "valid"}, {"type": "heading", "level": 10, "text": "bad"}],
            [{"type": "table", "data": [["a", "b"], ["only one"]]}],
        ]
        for blocks in invalid_batches:
            with self.subTest(blocks=blocks), patch.object(word_mcp, "_get_active_doc") as get_doc:
                with self.assertRaises(ValueError):
                    word_mcp.append_blocks(blocks)
                get_doc.assert_not_called()

    def test_empty_and_over_limit_batches_are_rejected(self):
        with patch.object(word_mcp, "_get_active_doc") as get_doc:
            with self.assertRaisesRegex(ValueError, "non-empty"):
                word_mcp.append_blocks([])
            with self.assertRaisesRegex(ValueError, "at most 100"):
                word_mcp.append_blocks([{"type": "page_break"}] * 101)
        get_doc.assert_not_called()

    def test_valid_blocks_append_text_heading_table_and_break(self):
        result = word_mcp.append_blocks([
            {"type": "heading", "text": "Summary", "level": 1},
            {"type": "paragraph", "text": "Details."},
            {"type": "table", "data": [["A", "B"], ["1", "2"]], "header_row": True},
            {"type": "page_break"},
        ])

        self.assertEqual(result["blocks"], 4)
        self.assertTrue(self.app.Visible)
        self.doc.Tables.Add.assert_called_once_with(self.doc.Content, 2, 2)
        self.assertEqual(self.table.Rows(1).Range.Font.Bold, -1)
        self.doc.Content.InsertBreak.assert_called_once_with(word_presets.WD_PAGE_BREAK)


class WordToolCatalogTests(unittest.TestCase):
    def test_priority_one_and_two_tools_are_registered(self):
        names = {tool["name"] for tool in word_mcp.TOOLS}
        expected = {
            "apply_report_template",
            "append_blocks",
            "get_document_format",
            "set_page_setup",
            "configure_style",
            "format_paragraph",
            "insert_page_number",
            "insert_toc",
            "insert_page_break",
            "update_fields",
        }
        self.assertEqual(len(names), 26)
        self.assertTrue(expected.issubset(names))


if __name__ == "__main__":
    unittest.main()
