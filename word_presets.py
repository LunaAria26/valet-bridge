"""Verified Microsoft Word built-in style and enum values for report presets."""

WD_STYLE_NORMAL = -1
WD_STYLE_TITLE = -63
WD_STYLE_HEADING_1 = -2
WD_STYLE_HEADING_2 = -3
WD_STYLE_HEADING_3 = -4
WD_STYLE_CAPTION = -35
WD_STYLE_LIST_BULLET = -49
WD_STYLE_LIST_NUMBER = -50
WD_STYLE_NORMAL_TABLE = -106
WD_STYLE_BIBLIOGRAPHY = -266

WD_ALIGN_LEFT = 0
WD_ALIGN_CENTER = 1
WD_ALIGN_RIGHT = 2
WD_ALIGN_JUSTIFY = 3

WD_LINE_SINGLE = 0
WD_LINE_ONE_AND_HALF = 1
WD_LINE_DOUBLE = 2
WD_LINE_MULTIPLE = 5

WD_PAPER_LETTER = 2
WD_PAPER_A4 = 7
WD_ORIENT_PORTRAIT = 0
WD_ORIENT_LANDSCAPE = 1
WD_WITHIN_TABLE = 12
WD_COLOR_AUTOMATIC = -16777216
WD_LANGUAGE_ENGLISH_US = 1033
WD_LANGUAGE_INDONESIAN = 1057
WD_HEADER_FOOTER_PRIMARY = 1
WD_PAGE_NUMBER_CENTER = 1
WD_PAGE_BREAK = 7


def _style(
    style_id,
    font_name,
    font_size,
    *,
    bold=False,
    italic=False,
    alignment=WD_ALIGN_LEFT,
    line_spacing_rule=WD_LINE_SINGLE,
    first_line_indent_cm=0,
    left_indent_cm=0,
    space_before=0,
    space_after=0,
    language_id=None,
    all_caps=False,
):
    return {
        "style_id": style_id,
        "font_name": font_name,
        "font_size": font_size,
        "bold": bold,
        "italic": italic,
        "alignment": alignment,
        "line_spacing_rule": line_spacing_rule,
        "first_line_indent_cm": first_line_indent_cm,
        "left_indent_cm": left_indent_cm,
        "space_before": space_before,
        "space_after": space_after,
        "language_id": language_id,
        "all_caps": all_caps,
    }


PRESETS = {
    "academic_id": {
        "paper": "A4",
        "orientation": "portrait",
        "margins_cm": None,
        "font_name": "Times New Roman",
        "font_size": 12,
        "line_spacing_rule": WD_LINE_ONE_AND_HALF,
        "alignment": WD_ALIGN_JUSTIFY,
        "first_line_indent_cm": 1.25,
        "language_id": WD_LANGUAGE_INDONESIAN,
        "page_number": True,
        "styles": [
            _style(WD_STYLE_NORMAL, "Times New Roman", 12, alignment=WD_ALIGN_JUSTIFY,
                   line_spacing_rule=WD_LINE_ONE_AND_HALF, first_line_indent_cm=1.25,
                   language_id=WD_LANGUAGE_INDONESIAN),
            _style(WD_STYLE_HEADING_1, "Times New Roman", 12, bold=True,
                   alignment=WD_ALIGN_CENTER, line_spacing_rule=WD_LINE_ONE_AND_HALF,
                   language_id=WD_LANGUAGE_INDONESIAN, all_caps=True),
            _style(WD_STYLE_HEADING_2, "Times New Roman", 12, bold=True,
                   alignment=WD_ALIGN_LEFT, line_spacing_rule=WD_LINE_ONE_AND_HALF,
                   language_id=WD_LANGUAGE_INDONESIAN),
            _style(WD_STYLE_HEADING_3, "Times New Roman", 12, bold=True, italic=True,
                   alignment=WD_ALIGN_LEFT, line_spacing_rule=WD_LINE_ONE_AND_HALF,
                   language_id=WD_LANGUAGE_INDONESIAN),
            _style(WD_STYLE_CAPTION, "Times New Roman", 11,
                   alignment=WD_ALIGN_LEFT, language_id=WD_LANGUAGE_INDONESIAN),
            _style(WD_STYLE_NORMAL_TABLE, "Times New Roman", 11,
                   alignment=WD_ALIGN_LEFT, language_id=WD_LANGUAGE_INDONESIAN),
            _style(WD_STYLE_BIBLIOGRAPHY, "Times New Roman", 12,
                   line_spacing_rule=WD_LINE_SINGLE, left_indent_cm=1.27,
                   first_line_indent_cm=-1.27, language_id=WD_LANGUAGE_INDONESIAN),
            _style(WD_STYLE_LIST_BULLET, "Times New Roman", 12,
                   language_id=WD_LANGUAGE_INDONESIAN),
            _style(WD_STYLE_LIST_NUMBER, "Times New Roman", 12,
                   language_id=WD_LANGUAGE_INDONESIAN),
        ],
    },
    "academic_en": {
        "paper": "A4",
        "orientation": "portrait",
        "margins_cm": {"top": 2.54, "right": 2.54, "bottom": 2.54, "left": 2.54},
        "font_name": "Times New Roman",
        "font_size": 12,
        "line_spacing_rule": WD_LINE_DOUBLE,
        "alignment": WD_ALIGN_LEFT,
        "first_line_indent_cm": 1.27,
        "language_id": WD_LANGUAGE_ENGLISH_US,
        "page_number": False,
        "styles": [
            _style(WD_STYLE_NORMAL, "Times New Roman", 12, alignment=WD_ALIGN_LEFT,
                   line_spacing_rule=WD_LINE_DOUBLE, first_line_indent_cm=1.27,
                   language_id=WD_LANGUAGE_ENGLISH_US),
            _style(WD_STYLE_HEADING_1, "Times New Roman", 12, bold=True,
                   alignment=WD_ALIGN_LEFT, line_spacing_rule=WD_LINE_DOUBLE,
                   language_id=WD_LANGUAGE_ENGLISH_US),
            _style(WD_STYLE_HEADING_2, "Times New Roman", 12, bold=True,
                   alignment=WD_ALIGN_LEFT, line_spacing_rule=WD_LINE_DOUBLE,
                   language_id=WD_LANGUAGE_ENGLISH_US),
            _style(WD_STYLE_HEADING_3, "Times New Roman", 12, bold=True, italic=True,
                   alignment=WD_ALIGN_LEFT, line_spacing_rule=WD_LINE_DOUBLE,
                   language_id=WD_LANGUAGE_ENGLISH_US),
            _style(WD_STYLE_CAPTION, "Times New Roman", 12,
                   alignment=WD_ALIGN_LEFT, line_spacing_rule=WD_LINE_DOUBLE,
                   language_id=WD_LANGUAGE_ENGLISH_US),
            _style(WD_STYLE_NORMAL_TABLE, "Times New Roman", 12,
                   alignment=WD_ALIGN_LEFT, line_spacing_rule=WD_LINE_DOUBLE,
                   language_id=WD_LANGUAGE_ENGLISH_US),
            _style(WD_STYLE_BIBLIOGRAPHY, "Times New Roman", 12,
                   alignment=WD_ALIGN_LEFT, line_spacing_rule=WD_LINE_DOUBLE,
                   left_indent_cm=1.27, first_line_indent_cm=-1.27,
                   language_id=WD_LANGUAGE_ENGLISH_US),
            _style(WD_STYLE_LIST_BULLET, "Times New Roman", 12,
                   alignment=WD_ALIGN_LEFT, line_spacing_rule=WD_LINE_DOUBLE,
                   language_id=WD_LANGUAGE_ENGLISH_US),
            _style(WD_STYLE_LIST_NUMBER, "Times New Roman", 12,
                   alignment=WD_ALIGN_LEFT, line_spacing_rule=WD_LINE_DOUBLE,
                   language_id=WD_LANGUAGE_ENGLISH_US),
        ],
    },
    "business": {
        "paper": "A4",
        "orientation": "portrait",
        "margins_cm": {"top": 2.54, "right": 2.54, "bottom": 2.54, "left": 2.54},
        "font_name": "Calibri",
        "font_size": 11,
        "line_spacing_rule": WD_LINE_MULTIPLE,
        "line_spacing_points": 12.65,
        "alignment": WD_ALIGN_LEFT,
        "first_line_indent_cm": 0,
        "language_id": WD_LANGUAGE_ENGLISH_US,
        "page_number": False,
        "styles": [
            _style(WD_STYLE_NORMAL, "Calibri", 11, alignment=WD_ALIGN_LEFT,
                   line_spacing_rule=WD_LINE_MULTIPLE, language_id=WD_LANGUAGE_ENGLISH_US),
            _style(WD_STYLE_HEADING_1, "Calibri", 11, bold=True,
                   line_spacing_rule=WD_LINE_MULTIPLE, language_id=WD_LANGUAGE_ENGLISH_US),
            _style(WD_STYLE_HEADING_2, "Calibri", 11, bold=True,
                   line_spacing_rule=WD_LINE_MULTIPLE, language_id=WD_LANGUAGE_ENGLISH_US),
            _style(WD_STYLE_HEADING_3, "Calibri", 11, bold=True, italic=True,
                   line_spacing_rule=WD_LINE_MULTIPLE, language_id=WD_LANGUAGE_ENGLISH_US),
            _style(WD_STYLE_CAPTION, "Calibri", 11, language_id=WD_LANGUAGE_ENGLISH_US),
            _style(WD_STYLE_NORMAL_TABLE, "Calibri", 11, language_id=WD_LANGUAGE_ENGLISH_US),
            _style(WD_STYLE_BIBLIOGRAPHY, "Calibri", 11, left_indent_cm=1.27,
                   first_line_indent_cm=-1.27, language_id=WD_LANGUAGE_ENGLISH_US),
            _style(WD_STYLE_LIST_BULLET, "Calibri", 11, language_id=WD_LANGUAGE_ENGLISH_US),
            _style(WD_STYLE_LIST_NUMBER, "Calibri", 11, language_id=WD_LANGUAGE_ENGLISH_US),
        ],
    },
}
