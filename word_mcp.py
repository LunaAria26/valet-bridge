#!/usr/bin/env python3
"""Microsoft Word MCP server over stdio using Windows COM automation (pywin32)."""

import json
import math
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import word_presets

_COM_INITIALIZED = False
MSO_FILE_DIALOG_FILE_PICKER = 3

try:
    import pythoncom
    import win32com.client
except ImportError:
    pythoncom = None
    win32com = None


def _ensure_com() -> None:
    global _COM_INITIALIZED
    if pythoncom is None or win32com is None:
        raise RuntimeError("pywin32 is not installed. Run: pip install pywin32")
    if not _COM_INITIALIZED:
        pythoncom.CoInitialize()
        _COM_INITIALIZED = True


def _get_word_app(create_if_missing: bool = False) -> Any:
    _ensure_com()
    try:
        app = win32com.client.GetActiveObject("Word.Application")
    except Exception as err:
        if not create_if_missing:
            raise RuntimeError(
                "Microsoft Word is not running. Open Microsoft Word first or call open_document / create_document."
            ) from err
        app = win32com.client.Dispatch("Word.Application")
        app.Visible = True
    return app


def _get_active_doc(create_if_missing: bool = False) -> tuple[Any, Any]:
    app = _get_word_app(create_if_missing=create_if_missing)
    if app.Documents.Count == 0:
        if not create_if_missing:
            raise RuntimeError("No active document is open in Microsoft Word.")
        doc = app.Documents.Add()
    else:
        doc = app.ActiveDocument
    return app, doc


STYLE_IDS = {
    "normal": word_presets.WD_STYLE_NORMAL,
    "title": word_presets.WD_STYLE_TITLE,
    "caption": word_presets.WD_STYLE_CAPTION,
    "bibliography": word_presets.WD_STYLE_BIBLIOGRAPHY,
    "normal table": word_presets.WD_STYLE_NORMAL_TABLE,
    "list bullet": word_presets.WD_STYLE_LIST_BULLET,
    "list number": word_presets.WD_STYLE_LIST_NUMBER,
    **{f"heading {level}": word_presets.WD_STYLE_HEADING_1 - level + 1 for level in range(1, 10)},
}
STYLE_LABELS = {
    key: key.title() if key.startswith("heading ") else key.title()
    for key in STYLE_IDS
}
PAPER_SIZES = {"letter": word_presets.WD_PAPER_LETTER, "a4": word_presets.WD_PAPER_A4}
ORIENTATIONS = {
    "portrait": word_presets.WD_ORIENT_PORTRAIT,
    "landscape": word_presets.WD_ORIENT_LANDSCAPE,
}
ALIGNMENTS = {
    "left": word_presets.WD_ALIGN_LEFT,
    "center": word_presets.WD_ALIGN_CENTER,
    "right": word_presets.WD_ALIGN_RIGHT,
    "justify": word_presets.WD_ALIGN_JUSTIFY,
}
LINE_SPACING = {
    "single": word_presets.WD_LINE_SINGLE,
    "1.5": word_presets.WD_LINE_ONE_AND_HALF,
    "double": word_presets.WD_LINE_DOUBLE,
}


def _style_id_for_name(name: str) -> int:
    if not isinstance(name, str):
        raise ValueError("style must be a supported built-in style name.")
    style_id = STYLE_IDS.get(name.strip().lower())
    if style_id is None:
        raise ValueError(f"Unsupported built-in Word style: {name}")
    return style_id


def _validate_margins(margins_cm: Any) -> Dict[str, float]:
    sides = ("top", "right", "bottom", "left")
    if not isinstance(margins_cm, dict) or set(margins_cm) != set(sides):
        raise ValueError("margins_cm must define exactly top, right, bottom, and left.")
    normalized = {}
    for side in sides:
        value = margins_cm[side]
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(float(value))
            or not 0 <= value <= 10
        ):
            raise ValueError(f"margins_cm.{side} must be a finite number from 0 to 10.")
        normalized[side] = float(value)
    return normalized


def _validate_nonnegative_number(value: Any, name: str, maximum: float) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(float(value))
        or not 0 <= value <= maximum
    ):
        raise ValueError(f"{name} must be a finite number from 0 to {maximum}.")
    return float(value)


def _validate_indent(value: Any, name: str) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(float(value))
        or not -10 <= value <= 10
    ):
        raise ValueError(f"{name} must be a finite number from -10 to 10.")
    return float(value)


def _line_spacing_value(value: Any) -> tuple[int, Optional[float]]:
    if isinstance(value, str):
        key = value.strip().lower()
        if key in LINE_SPACING:
            return LINE_SPACING[key], None
        try:
            value = float(key)
        except ValueError as error:
            raise ValueError("line_spacing must be single, 1.5, double, or a multiple from 0.5 to 5.") from error
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
        raise ValueError("line_spacing must be single, 1.5, double, or a multiple from 0.5 to 5.")
    spacing = float(value)
    if spacing == 1:
        return word_presets.WD_LINE_SINGLE, None
    if spacing == 1.5:
        return word_presets.WD_LINE_ONE_AND_HALF, None
    if spacing == 2:
        return word_presets.WD_LINE_DOUBLE, None
    if not 0.5 <= spacing <= 5:
        raise ValueError("line_spacing multiple must be from 0.5 to 5.")
    return word_presets.WD_LINE_MULTIPLE, 12 * spacing


def _apply_style_definition(app: Any, doc: Any, definition: Dict[str, Any]) -> None:
    def assign(target: Any, label: str, compute: Any) -> None:
        # Name the failing property so a raw COM HRESULT can be traced.
        try:
            setattr(target, label.rsplit(".", 1)[-1], compute())
        except Exception as error:
            raise RuntimeError(f"{label}: {error}") from error

    try:
        style = doc.Styles(definition["style_id"])
        font = style.Font
        paragraph = style.ParagraphFormat
    except Exception as error:
        raise RuntimeError(f"get style object: {error}") from error
    assign(font, "Font.Name", lambda: definition["font_name"])
    assign(font, "Font.Size", lambda: definition["font_size"])
    assign(font, "Font.Bold", lambda: -1 if definition["bold"] else 0)
    assign(font, "Font.Italic", lambda: -1 if definition["italic"] else 0)
    assign(font, "Font.Color", lambda: word_presets.WD_COLOR_AUTOMATIC)
    assign(font, "Font.AllCaps", lambda: bool(definition["all_caps"]))
    assign(paragraph, "ParagraphFormat.Alignment", lambda: definition["alignment"])
    assign(paragraph, "ParagraphFormat.LineSpacingRule", lambda: definition["line_spacing_rule"])
    if definition.get("line_spacing_points") is not None:
        assign(paragraph, "ParagraphFormat.LineSpacing", lambda: definition["line_spacing_points"])
    assign(
        paragraph,
        "ParagraphFormat.FirstLineIndent",
        lambda: app.CentimetersToPoints(definition["first_line_indent_cm"]),
    )
    assign(
        paragraph,
        "ParagraphFormat.LeftIndent",
        lambda: app.CentimetersToPoints(definition["left_indent_cm"]),
    )
    assign(paragraph, "ParagraphFormat.SpaceBefore", lambda: definition["space_before"])
    assign(paragraph, "ParagraphFormat.SpaceAfter", lambda: definition["space_after"])
    if definition.get("language_id") is not None:
        assign(style, "Style.LanguageID", lambda: definition["language_id"])


def _apply_page_setup(
    app: Any,
    doc: Any,
    paper: str,
    orientation: str,
    margins: Optional[Dict[str, float]],
) -> None:
    paper_key = paper.strip().lower()
    orientation_key = orientation.strip().lower()
    if paper_key not in PAPER_SIZES:
        raise ValueError("paper must be A4 or Letter.")
    if orientation_key not in ORIENTATIONS:
        raise ValueError("orientation must be portrait or landscape.")
    for index in range(1, int(doc.Sections.Count) + 1):
        page_setup = doc.Sections.Item(index).PageSetup
        page_setup.PaperSize = PAPER_SIZES[paper_key]
        page_setup.Orientation = ORIENTATIONS[orientation_key]
        if margins is not None:
            page_setup.TopMargin = app.CentimetersToPoints(margins["top"])
            page_setup.RightMargin = app.CentimetersToPoints(margins["right"])
            page_setup.BottomMargin = app.CentimetersToPoints(margins["bottom"])
            page_setup.LeftMargin = app.CentimetersToPoints(margins["left"])


def _ensure_page_number(
    section: Any,
    alignment: int,
    start_at: Optional[int] = None,
    position: str = "footer",
) -> None:
    collection = section.Footers if position == "footer" else section.Headers
    header_footer = collection.Item(word_presets.WD_HEADER_FOOTER_PRIMARY)
    pages = header_footer.PageNumbers
    if int(pages.Count) == 0:
        pages.Add(alignment, True)
    else:
        pages.Item(1).Alignment = alignment
    if start_at is not None:
        pages.StartingNumber = start_at


def apply_report_template(
    preset: str,
    font_name: Optional[str] = None,
    font_size: Optional[float] = None,
    line_spacing: Optional[Any] = None,
    margins_cm: Optional[Dict[str, float]] = None,
    justify: Optional[bool] = None,
    paper: Optional[str] = None,
) -> Dict[str, Any]:
    preset_key = preset.strip().lower() if isinstance(preset, str) else ""
    if preset_key not in word_presets.PRESETS:
        raise ValueError("preset must be academic_id, academic_en, or business.")
    if font_name is not None and (not isinstance(font_name, str) or not font_name.strip()):
        raise ValueError("font_name must be a non-empty string.")
    if font_size is not None and (
        isinstance(font_size, bool)
        or not isinstance(font_size, (int, float))
        or not math.isfinite(float(font_size))
        or not 6 <= float(font_size) <= 72
    ):
        raise ValueError("font_size must be a finite number from 6 to 72.")
    if justify is not None and not isinstance(justify, bool):
        raise ValueError("justify must be a boolean.")

    settings = word_presets.PRESETS[preset_key]
    resolved_margins = margins_cm if margins_cm is not None else settings["margins_cm"]
    if resolved_margins is not None:
        resolved_margins = _validate_margins(resolved_margins)
    resolved_paper = paper or settings["paper"]
    if not isinstance(resolved_paper, str) or resolved_paper.strip().lower() not in PAPER_SIZES:
        raise ValueError("paper must be A4 or Letter.")
    resolved_font = font_name.strip() if font_name else settings["font_name"]
    resolved_size = float(font_size) if font_size is not None else float(settings["font_size"])
    if line_spacing is None:
        spacing_rule = settings["line_spacing_rule"]
        spacing_points = settings.get("line_spacing_points")
    else:
        spacing_rule, spacing_points = _line_spacing_value(line_spacing)

    style_definitions = []
    for original in settings["styles"]:
        definition = dict(original)
        if font_name is not None:
            definition["font_name"] = resolved_font
        if font_size is not None:
            definition["font_size"] = resolved_size
        if line_spacing is not None:
            definition["line_spacing_rule"] = spacing_rule
            definition["line_spacing_points"] = spacing_points
        elif settings.get("line_spacing_points") is not None:
            definition["line_spacing_points"] = settings["line_spacing_points"]
        if justify is not None and definition["style_id"] == word_presets.WD_STYLE_NORMAL:
            definition["alignment"] = (
                word_presets.WD_ALIGN_JUSTIFY if justify else word_presets.WD_ALIGN_LEFT
            )
        style_definitions.append(definition)

    app, doc = _get_active_doc(create_if_missing=False)
    try:
        _apply_page_setup(app, doc, resolved_paper, settings["orientation"], resolved_margins)
    except Exception as error:
        raise RuntimeError(f"Failed to apply {preset_key} page setup: {error}") from error
    for definition in style_definitions:
        try:
            _apply_style_definition(app, doc, definition)
        except Exception as error:
            raise RuntimeError(
                f"Failed to apply {preset_key} style ID {definition['style_id']}: {error}"
            ) from error
    if settings["page_number"]:
        for index in range(1, int(doc.Sections.Count) + 1):
            try:
                _ensure_page_number(
                    doc.Sections.Item(index),
                    word_presets.WD_PAGE_NUMBER_CENTER,
                    1,
                )
            except Exception as error:
                raise RuntimeError(
                    f"Failed to apply {preset_key} page number in section {index}: {error}"
                ) from error
    return {
        "status": "template_applied",
        "preset": preset_key,
        "paper": resolved_paper,
        "margins_cm": resolved_margins,
        "margins_preserved": resolved_margins is None,
        "sections": int(doc.Sections.Count),
        "styles_updated": len(style_definitions),
    }


def set_page_setup(paper: str, orientation: str, margins_cm: Dict[str, float]) -> Dict[str, Any]:
    margins = _validate_margins(margins_cm)
    if not isinstance(paper, str) or not isinstance(orientation, str):
        raise ValueError("paper and orientation must be strings.")
    app, doc = _get_active_doc(create_if_missing=False)
    _apply_page_setup(app, doc, paper, orientation, margins)
    return {"status": "page_setup_updated", "sections": int(doc.Sections.Count), "margins_cm": margins}


def configure_style(
    style: str,
    font_name: Optional[str] = None,
    font_size: Optional[float] = None,
    bold: Optional[bool] = None,
    italic: Optional[bool] = None,
    align: Optional[str] = None,
    line_spacing: Optional[Any] = None,
    first_line_indent_cm: Optional[float] = None,
    space_before: Optional[float] = None,
    space_after: Optional[float] = None,
) -> Dict[str, Any]:
    style_id = _style_id_for_name(style)
    if font_name is not None and (not isinstance(font_name, str) or not font_name.strip()):
        raise ValueError("font_name must be a non-empty string.")
    if font_size is not None and (
        isinstance(font_size, bool) or not isinstance(font_size, (int, float))
        or not math.isfinite(float(font_size)) or not 6 <= float(font_size) <= 72
    ):
        raise ValueError("font_size must be a finite number from 6 to 72.")
    for name, value in (("bold", bold), ("italic", italic)):
        if value is not None and not isinstance(value, bool):
            raise ValueError(f"{name} must be a boolean.")
    if align is not None and (not isinstance(align, str) or align.strip().lower() not in ALIGNMENTS):
        raise ValueError("align must be left, center, right, or justify.")
    indent = None
    if first_line_indent_cm is not None:
        indent = _validate_indent(first_line_indent_cm, "first_line_indent_cm")
    spaces = {}
    for name, value in (("space_before", space_before), ("space_after", space_after)):
        if value is not None:
            spaces[name] = _validate_nonnegative_number(value, name, maximum=1000)
    line_rule, line_points = (None, None)
    if line_spacing is not None:
        line_rule, line_points = _line_spacing_value(line_spacing)

    app, doc = _get_active_doc(create_if_missing=False)
    word_style = doc.Styles(style_id)
    if font_name is not None:
        word_style.Font.Name = font_name.strip()
    if font_size is not None:
        word_style.Font.Size = float(font_size)
    if bold is not None:
        word_style.Font.Bold = -1 if bold else 0
    if italic is not None:
        word_style.Font.Italic = -1 if italic else 0
    if align is not None:
        word_style.ParagraphFormat.Alignment = ALIGNMENTS[align.strip().lower()]
    if line_rule is not None:
        word_style.ParagraphFormat.LineSpacingRule = line_rule
        if line_points is not None:
            word_style.ParagraphFormat.LineSpacing = line_points
    if indent is not None:
        word_style.ParagraphFormat.FirstLineIndent = app.CentimetersToPoints(indent)
    for name, value in spaces.items():
        setattr(word_style.ParagraphFormat, "SpaceBefore" if name == "space_before" else "SpaceAfter", value)
    return {"status": "style_configured", "style_id": style_id}


def format_paragraph(
    index: int,
    align: Optional[str] = None,
    line_spacing: Optional[Any] = None,
    first_line_indent_cm: Optional[float] = None,
    left_indent_cm: Optional[float] = None,
    hanging_indent_cm: Optional[float] = None,
) -> Dict[str, Any]:
    if type(index) is not int or index < 1:
        raise ValueError("index must be a positive integer.")
    if align is not None and (not isinstance(align, str) or align.strip().lower() not in ALIGNMENTS):
        raise ValueError("align must be left, center, right, or justify.")
    if first_line_indent_cm is not None and hanging_indent_cm is not None:
        raise ValueError("first_line_indent_cm and hanging_indent_cm cannot both be set.")
    first_indent = (
        _validate_indent(first_line_indent_cm, "first_line_indent_cm")
        if first_line_indent_cm is not None else None
    )
    hanging_indent = (
        _validate_nonnegative_number(hanging_indent_cm, "hanging_indent_cm", 10)
        if hanging_indent_cm is not None else None
    )
    left_indent = (
        _validate_nonnegative_number(left_indent_cm, "left_indent_cm", 10)
        if left_indent_cm is not None else None
    )
    app, doc = _get_active_doc(create_if_missing=False)
    total = int(doc.Paragraphs.Count)
    if index > total:
        raise IndexError(f"Paragraph index {index} out of range (1..{total}).")
    paragraph_range = doc.Paragraphs.Item(index).Range
    paragraph_format = paragraph_range.ParagraphFormat
    if align is not None:
        paragraph_format.Alignment = ALIGNMENTS[align.strip().lower()]
    if line_spacing is not None:
        rule, points = _line_spacing_value(line_spacing)
        paragraph_format.LineSpacingRule = rule
        if points is not None:
            paragraph_format.LineSpacing = points
    if first_indent is not None:
        paragraph_format.FirstLineIndent = app.CentimetersToPoints(first_indent)
    if hanging_indent is not None:
        paragraph_format.LeftIndent = app.CentimetersToPoints(
            hanging_indent if left_indent is None else left_indent
        )
        paragraph_format.FirstLineIndent = app.CentimetersToPoints(-hanging_indent)
    elif left_indent is not None:
        paragraph_format.LeftIndent = app.CentimetersToPoints(left_indent)
    return {"status": "paragraph_formatted", "index": index}


def insert_page_number(
    position: str = "footer",
    align: str = "center",
    start_at: Optional[int] = None,
) -> Dict[str, Any]:
    position_key = position.strip().lower() if isinstance(position, str) else ""
    align_key = align.strip().lower() if isinstance(align, str) else ""
    if position_key not in ("header", "footer"):
        raise ValueError("position must be header or footer.")
    page_alignments = {
        "left": 0,
        "center": word_presets.WD_PAGE_NUMBER_CENTER,
        "right": 2,
    }
    if align_key not in page_alignments:
        raise ValueError("align must be left, center, or right.")
    if start_at is not None and (type(start_at) is not int or not 1 <= start_at <= 32767):
        raise ValueError("start_at must be an integer from 1 to 32767.")
    _, doc = _get_active_doc(create_if_missing=False)
    for index in range(1, int(doc.Sections.Count) + 1):
        _ensure_page_number(
            doc.Sections.Item(index),
            page_alignments[align_key],
            start_at,
            position_key,
        )
    return {
        "status": "page_number_inserted",
        "position": position_key,
        "alignment": align_key,
        "sections": int(doc.Sections.Count),
    }


def insert_toc(upper_level: int = 1, lower_level: int = 3) -> Dict[str, Any]:
    if type(upper_level) is not int or type(lower_level) is not int:
        raise ValueError("upper_level and lower_level must be integers.")
    if not 1 <= upper_level <= lower_level <= 9:
        raise ValueError("heading levels must satisfy 1 <= upper_level <= lower_level <= 9.")
    _, doc = _get_active_doc(create_if_missing=False)
    end_range = doc.Content
    end_range.Collapse(0)
    doc.TablesOfContents.Add(
        end_range, True, upper_level, lower_level, False, "", True, True, "", True, True, False
    )
    return {
        "status": "toc_inserted",
        "upper_level": upper_level,
        "lower_level": lower_level,
        "count": int(doc.TablesOfContents.Count),
    }


def insert_page_break() -> Dict[str, Any]:
    _, doc = _get_active_doc(create_if_missing=False)
    end_range = doc.Content
    end_range.Collapse(0)
    end_range.InsertBreak(word_presets.WD_PAGE_BREAK)
    return {"status": "page_break_inserted", "document": str(doc.Name)}


def update_fields() -> Dict[str, Any]:
    _, doc = _get_active_doc(create_if_missing=False)
    updated_fields = int(doc.Fields.Update())
    updated_tocs = 0
    for index in range(1, int(doc.TablesOfContents.Count) + 1):
        doc.TablesOfContents.Item(index).Update()
        updated_tocs += 1
    return {
        "status": "fields_updated",
        "fields_updated": updated_fields,
        "tables_of_contents_updated": updated_tocs,
    }


def get_document_format() -> Dict[str, Any]:
    _, doc = _get_active_doc(create_if_missing=False)
    paper_names = {value: key for key, value in PAPER_SIZES.items()}
    orientation_names = {value: key for key, value in ORIENTATIONS.items()}
    sections = []
    for index in range(1, int(doc.Sections.Count) + 1):
        page_setup = doc.Sections.Item(index).PageSetup
        sections.append({
            "index": index,
            "paper": paper_names.get(int(page_setup.PaperSize), "custom"),
            "orientation": orientation_names.get(int(page_setup.Orientation), "unknown"),
            "margins_cm": {
                "top": float(page_setup.TopMargin) / 28.3464567,
                "right": float(page_setup.RightMargin) / 28.3464567,
                "bottom": float(page_setup.BottomMargin) / 28.3464567,
                "left": float(page_setup.LeftMargin) / 28.3464567,
            },
        })
    style_format = []
    for name, style_id in STYLE_IDS.items():
        if name.startswith("heading ") and name.split()[-1] not in ("1", "2", "3"):
            continue
        style = doc.Styles(style_id)
        paragraph = style.ParagraphFormat
        style_format.append({
            "style": STYLE_LABELS[name],
            "font_name": str(style.Font.Name),
            "font_size": float(style.Font.Size),
            "bold": bool(style.Font.Bold),
            "italic": bool(style.Font.Italic),
            "alignment": int(paragraph.Alignment),
            "line_spacing_rule": int(paragraph.LineSpacingRule),
            "line_spacing_points": float(paragraph.LineSpacing),
            "first_line_indent_cm": float(paragraph.FirstLineIndent) / 28.3464567,
            "left_indent_cm": float(paragraph.LeftIndent) / 28.3464567,
            "space_before": float(paragraph.SpaceBefore),
            "space_after": float(paragraph.SpaceAfter),
            "language_id": int(style.LanguageID),
        })
    return {
        "document": str(doc.Name),
        "section_count": len(sections),
        "sections": sections,
        "styles": style_format,
    }


def get_word_status() -> Dict[str, Any]:
    _ensure_com()
    try:
        app = win32com.client.GetActiveObject("Word.Application")
    except Exception:
        return {
            "word_running": False,
            "document_count": 0,
            "active_document": None,
            "documents": [],
        }

    docs: List[Dict[str, Any]] = []
    for i in range(1, app.Documents.Count + 1):
        d = app.Documents.Item(i)
        docs.append({
            "index": i,
            "name": str(d.Name),
            "full_name": str(d.FullName),
            "saved": bool(d.Saved),
        })

    active_info: Optional[Dict[str, Any]] = None
    if app.Documents.Count > 0:
        active = app.ActiveDocument
        active_info = {
            "name": str(active.Name),
            "full_name": str(active.FullName),
            "saved": bool(active.Saved),
            "words": int(active.Words.Count),
            "paragraphs": int(active.Paragraphs.Count),
            "pages": int(active.ComputeStatistics(2)),
        }

    return {
        "word_running": True,
        "version": str(app.Version),
        "document_count": int(app.Documents.Count),
        "active_document": active_info,
        "documents": docs,
    }


def create_document() -> Dict[str, Any]:
    app = _get_word_app(create_if_missing=True)
    doc = app.Documents.Add()
    app.Visible = True
    app.Activate()
    return {
        "status": "created",
        "name": str(doc.Name),
    }


def open_document(path: str) -> Dict[str, Any]:
    if not path or not path.strip():
        raise ValueError("Document path cannot be empty.")
    target = Path(path).expanduser().resolve()
    if target.suffix.casefold() not in {".doc", ".docx"}:
        raise ValueError("Only .doc and .docx files can be opened.")
    if not target.is_file():
        raise FileNotFoundError(f"File not found: {target}")
    app = _get_word_app(create_if_missing=True)
    app.Visible = True
    doc = app.Documents.Open(str(target))
    doc.Activate()
    app.Activate()
    return {
        "status": "opened",
        "name": str(doc.Name),
        "full_name": str(doc.FullName),
    }


def choose_document() -> Dict[str, Any]:
    app = _get_word_app(create_if_missing=True)
    app.Visible = True
    dialog = app.FileDialog(MSO_FILE_DIALOG_FILE_PICKER)
    dialog.Title = "Choose a Word document"
    dialog.AllowMultiSelect = False
    dialog.Filters.Clear()
    dialog.Filters.Add("Word documents", "*.doc;*.docx")
    if int(dialog.Show()) != -1:
        return {
            "status": "cancelled",
            "message": "No Word document was selected.",
        }

    selected_items = dialog.SelectedItems
    if int(selected_items.Count) != 1:
        raise RuntimeError("The Word file picker returned no selected document.")
    return open_document(str(selected_items.Item(1)))


def save_document(
    path: Optional[str] = None,
    overwrite: bool = False,
) -> Dict[str, Any]:
    if not isinstance(overwrite, bool):
        raise ValueError("'overwrite' must be a boolean.")
    if overwrite and not (path and path.strip()):
        raise ValueError("'overwrite' is only valid when a Save As path is provided.")

    save_target: Optional[Tuple[Path, int]] = None
    if path and path.strip():
        target = Path(path).expanduser().resolve()
        save_formats = {".doc": 0, ".docx": 16, ".pdf": 17}
        file_format = save_formats.get(target.suffix.casefold())
        if file_format is None:
            raise ValueError("Save As supports only .doc, .docx, and .pdf files.")
        if target.exists() and not target.is_file():
            raise ValueError(f"Save As target is not a file: {target}")
        if target.exists() and not overwrite:
            raise FileExistsError(
                f"File already exists: {target}. Set overwrite=true to replace it."
            )
        save_target = (target, file_format)

    _, doc = _get_active_doc(create_if_missing=False)
    if save_target is not None:
        target, file_format = save_target
        target.parent.mkdir(parents=True, exist_ok=True)
        doc.SaveAs2(str(target), file_format)
    else:
        if not doc.Path:
            raise ValueError("Document has never been saved. Provide a 'path' parameter to Save As.")
        doc.Save()
    return {
        "status": "saved",
        "name": str(doc.Name),
        "full_name": str(doc.FullName),
    }


def read_document(max_chars: int = 20000) -> Dict[str, Any]:
    _, doc = _get_active_doc(create_if_missing=False)
    raw_text = str(doc.Content.Text or "").replace("\r", "\n")
    truncated = len(raw_text) > max_chars
    return {
        "name": str(doc.Name),
        "full_name": str(doc.FullName),
        "total_chars": len(raw_text),
        "truncated": truncated,
        "text": raw_text[:max_chars],
    }


def read_paragraphs(start_index: int = 1, end_index: int = 50) -> Dict[str, Any]:
    _, doc = _get_active_doc(create_if_missing=False)
    total = int(doc.Paragraphs.Count)
    start = max(1, int(start_index))
    end = min(total, max(start, int(end_index)))
    items: List[Dict[str, Any]] = []
    for idx in range(start, end + 1):
        para = doc.Paragraphs.Item(idx)
        text = str(para.Range.Text or "").rstrip("\r\x07")
        style_name = ""
        try:
            style_name = str(para.Style.NameLocal)
        except Exception:
            style_name = ""
        items.append({
            "index": idx,
            "style": style_name,
            "text": text,
            "in_table": bool(para.Range.Information(12)),  # wdWithInTable
        })
    return {
        "name": str(doc.Name),
        "total_paragraphs": total,
        "start_index": start,
        "end_index": end,
        "paragraphs": items,
    }


def get_selection() -> Dict[str, Any]:
    app, doc = _get_active_doc(create_if_missing=False)
    sel = app.Selection
    text = str(sel.Text or "").replace("\r", "\n")
    return {
        "document": str(doc.Name),
        "start": int(sel.Start),
        "end": int(sel.End),
        "selected_text": text,
    }


def type_at_cursor(text: str, new_paragraph: bool = False) -> Dict[str, Any]:
    if not isinstance(text, str):
        raise ValueError("Text must be a string.")
    app, doc = _get_active_doc(create_if_missing=True)
    app.Visible = True
    sel = app.Selection
    normalized = text.replace("\r\n", "\n").replace("\n", "\r")
    sel.TypeText(normalized)
    if new_paragraph:
        sel.TypeParagraph()
    return {
        "status": "typed",
        "document": str(doc.Name),
        "chars_inserted": len(text),
    }


def append_paragraph(text: str, style: Optional[str] = None) -> Dict[str, Any]:
    if not isinstance(text, str):
        raise ValueError("Text must be a string.")
    app, doc = _get_active_doc(create_if_missing=True)
    app.Visible = True
    end_range = doc.Content
    end_range.Collapse(0)  # wdCollapseEnd = 0
    if len(str(doc.Content.Text or "")) > 1 and not str(doc.Content.Text).endswith("\r"):
        end_range.InsertAfter("\r")
        end_range.Collapse(0)
    normalized = text.replace("\r\n", "\n").replace("\n", "\r")
    end_range.InsertAfter(normalized)
    if style:
        try:
            end_range.Style = style
        except Exception as err:
            raise ValueError(f"Invalid Word style '{style}': {err}") from err
    end_range.InsertAfter("\r")
    end_range.Collapse(0)
    end_range.Select()
    return {
        "status": "appended",
        "document": str(doc.Name),
        "total_paragraphs": int(doc.Paragraphs.Count),
    }


def insert_heading(text: str, level: int = 1) -> Dict[str, Any]:
    lvl = max(1, min(9, int(level)))
    return append_paragraph(text, style=f"Heading {lvl}")


def replace_text(
    find_text: str,
    replace_with: str,
    replace_all: bool = False,
    match_case: bool = False,
    whole_word: bool = False,
) -> Dict[str, Any]:
    if not find_text:
        raise ValueError("find_text cannot be empty.")
    _, doc = _get_active_doc(create_if_missing=False)
    content = doc.Content
    find_obj = content.Find
    find_obj.ClearFormatting()
    find_obj.Replacement.ClearFormatting()
    find_obj.Text = find_text.replace("\r\n", "\n").replace("\n", "\r")
    find_obj.Replacement.Text = replace_with.replace("\r\n", "\n").replace("\n", "\r")
    find_obj.Forward = True
    find_obj.Wrap = 1  # wdFindContinue
    find_obj.Format = False
    find_obj.MatchCase = bool(match_case)
    find_obj.MatchWholeWord = bool(whole_word)
    find_obj.MatchWildcards = False

    replace_mode = 2 if replace_all else 1  # wdReplaceAll=2, wdReplaceOne=1
    executed = bool(find_obj.Execute(
        find_obj.Text,
        bool(match_case),
        bool(whole_word),
        False,
        False,
        False,
        True,
        1,  # wdFindContinue
        False,
        find_obj.Replacement.Text,
        replace_mode,
    ))
    return {
        "status": "replaced" if executed else "not_found",
        "matched": executed,
        "document": str(doc.Name),
        "replace_all": bool(replace_all),
    }


def edit_paragraph(
    index: int,
    new_text: str,
    style: Optional[str] = None,
    allow_table: bool = False,
) -> Dict[str, Any]:
    if not isinstance(allow_table, bool):
        raise ValueError("allow_table must be a boolean.")
    _, doc = _get_active_doc(create_if_missing=False)
    total = int(doc.Paragraphs.Count)
    idx = int(index)
    if idx < 1 or idx > total:
        raise IndexError(f"Paragraph index {idx} out of range (1..{total}).")
    para = doc.Paragraphs.Item(idx)
    rng = para.Range
    if bool(rng.Information(12)) and not allow_table:  # wdWithInTable
        raise ValueError("Paragraph is inside a table; pass allow_table=true to edit it.")
    if rng.End > rng.Start:
        rng.End = rng.End - 1  # preserve trailing paragraph mark
    rng.Text = new_text.replace("\r\n", "\n").replace("\n", "\r")
    if style:
        try:
            para.Style = style
        except Exception as err:
            raise ValueError(f"Invalid Word style '{style}': {err}") from err
    rng.Select()
    return {
        "status": "updated",
        "index": idx,
        "document": str(doc.Name),
    }


def delete_paragraph(index: int, allow_table: bool = False) -> Dict[str, Any]:
    if not isinstance(allow_table, bool):
        raise ValueError("allow_table must be a boolean.")
    _, doc = _get_active_doc(create_if_missing=False)
    total = int(doc.Paragraphs.Count)
    idx = int(index)
    if idx < 1 or idx > total:
        raise IndexError(f"Paragraph index {idx} out of range (1..{total}).")
    para = doc.Paragraphs.Item(idx)
    if bool(para.Range.Information(12)) and not allow_table:  # wdWithInTable
        raise ValueError("Paragraph is inside a table; pass allow_table=true to delete it.")
    para.Range.Delete()
    return {
        "status": "deleted",
        "deleted_index": idx,
        "remaining_paragraphs": int(doc.Paragraphs.Count),
    }


def format_selection(
    bold: Optional[bool] = None,
    italic: Optional[bool] = None,
    underline: Optional[bool] = None,
    font_name: Optional[str] = None,
    font_size: Optional[float] = None,
    alignment: Optional[str] = None,
) -> Dict[str, Any]:
    app, doc = _get_active_doc(create_if_missing=False)
    sel = app.Selection
    font = sel.Font
    if bold is not None:
        font.Bold = -1 if bold else 0
    if italic is not None:
        font.Italic = -1 if italic else 0
    if underline is not None:
        font.Underline = 1 if underline else 0
    if font_name:
        font.Name = font_name
    if font_size is not None:
        font.Size = float(font_size)
    if alignment:
        align_map = {
            "left": 0,       # wdAlignParagraphLeft
            "center": 1,     # wdAlignParagraphCenter
            "right": 2,      # wdAlignParagraphRight
            "justify": 3,    # wdAlignParagraphJustify
        }
        key = alignment.strip().lower()
        if key not in align_map:
            raise ValueError("alignment must be one of: left, center, right, justify.")
        sel.ParagraphFormat.Alignment = align_map[key]
    return {
        "status": "formatted",
        "document": str(doc.Name),
    }


def _normalize_table_data(data: Any, rows: int, cols: int) -> Optional[List[List[str]]]:
    if isinstance(data, str):
        try:
            data = json.loads(data)
        except json.JSONDecodeError as error:
            raise ValueError("data string must contain valid JSON.") from error
    if data is None:
        return None
    if not isinstance(data, list) or any(not isinstance(row, list) for row in data):
        raise ValueError("data must be a list of lists.")
    if len(data) > rows:
        raise ValueError("data cannot contain more rows than the table.")
    normalized_data: List[List[str]] = []
    for row_index, row in enumerate(data, start=1):
        if len(row) != cols:
            raise ValueError(f"data row {row_index} must contain exactly {cols} cells.")
        if any(isinstance(value, (dict, list)) for value in row):
            raise ValueError(f"data row {row_index} cells must be scalar values.")
        normalized_data.append(["" if value is None else str(value) for value in row])
    return normalized_data


def _insert_table_at_range(
    app: Any,
    doc: Any,
    end_range: Any,
    rows: int,
    cols: int,
    data: Optional[List[List[str]]],
    header_row: bool,
    style: str,
    col_widths_cm: Optional[List[float]],
    autofit: bool,
) -> Any:
    table = doc.Tables.Add(end_range, rows, cols)
    table.Style = style.strip()
    table.AllowAutoFit = autofit
    if col_widths_cm is not None:
        for col_index, width in enumerate(col_widths_cm, start=1):
            table.Columns.Item(col_index).Width = app.CentimetersToPoints(float(width))
    if data is not None:
        for row_index, row in enumerate(data, start=1):
            for col_index, value in enumerate(row, start=1):
                table.Cell(row_index, col_index).Range.Text = value
    if header_row:
        table.Rows(1).Range.Font.Bold = -1
    after_range = table.Range
    after_range.Collapse(0)
    after_range.InsertAfter("\r")
    after_range.Collapse(0)
    return table


def insert_table(
    rows: int,
    cols: int,
    data: Optional[Any] = None,
    header_row: bool = False,
    style: str = "Table Grid",
    col_widths_cm: Optional[List[float]] = None,
    autofit: bool = True,
) -> Dict[str, Any]:
    if type(rows) is not int or not 1 <= rows <= 100:
        raise ValueError("rows must be an integer from 1 to 100.")
    if type(cols) is not int or not 1 <= cols <= 30:
        raise ValueError("cols must be an integer from 1 to 30.")
    if not isinstance(header_row, bool):
        raise ValueError("header_row must be a boolean.")
    if not isinstance(style, str) or not style.strip():
        raise ValueError("style must be a non-empty string.")
    if not isinstance(autofit, bool):
        raise ValueError("autofit must be a boolean.")

    data = _normalize_table_data(data, rows, cols)

    if col_widths_cm is not None:
        if (
            not isinstance(col_widths_cm, list)
            or len(col_widths_cm) != cols
            or any(
                isinstance(width, bool)
                or not isinstance(width, (int, float))
                or not math.isfinite(float(width))
                or width <= 0
                for width in col_widths_cm
            )
        ):
            raise ValueError("col_widths_cm must contain one positive finite number per column.")

    app, doc = _get_active_doc(create_if_missing=True)
    app.Visible = True
    end_range = doc.Content
    end_range.Collapse(0)
    table = _insert_table_at_range(
        app, doc, end_range, rows, cols, data, header_row, style, col_widths_cm, autofit
    )
    after_range = table.Range
    after_range.Collapse(0)
    after_range.Select()
    return {
        "status": "table_inserted",
        "rows": rows,
        "cols": cols,
        "document": str(doc.Name),
    }


def _validate_blocks(blocks: Any) -> List[Dict[str, Any]]:
    if not isinstance(blocks, list) or not blocks:
        raise ValueError("blocks must be a non-empty array.")
    if len(blocks) > 100:
        raise ValueError("append_blocks accepts at most 100 blocks.")
    normalized = []
    allowed_types = {"heading", "paragraph", "bullet", "numbered", "table", "page_break", "caption"}
    for index, block in enumerate(blocks, start=1):
        if not isinstance(block, dict):
            raise ValueError(f"block {index} must be an object.")
        block_type = block.get("type")
        if not isinstance(block_type, str):
            raise ValueError(f"block {index} type must be a string.")
        if block_type not in allowed_types:
            raise ValueError(f"block {index} has an unsupported type.")
        if block_type == "page_break":
            allowed_keys = {"type"}
        elif block_type == "table":
            allowed_keys = {"type", "data", "header_row", "style"}
        elif block_type == "heading":
            allowed_keys = {"type", "text", "level", "style"}
        else:
            allowed_keys = {"type", "text", "style"}
        if set(block) - allowed_keys:
            raise ValueError(f"block {index} contains unsupported properties.")
        entry = {"type": block_type}
        if block_type == "page_break":
            normalized.append(entry)
            continue
        if block_type == "table":
            raw_data = block.get("data")
            if not isinstance(raw_data, list) or not raw_data or not isinstance(raw_data[0], list):
                raise ValueError(f"block {index} table data must be a non-empty list of rows.")
            row_count = len(raw_data)
            col_count = len(raw_data[0])
            if not 1 <= row_count <= 100 or not 1 <= col_count <= 30:
                raise ValueError(f"block {index} table dimensions are outside the supported range.")
            entry["data"] = _normalize_table_data(raw_data, row_count, col_count)
            header_row = block.get("header_row", False)
            if not isinstance(header_row, bool):
                raise ValueError(f"block {index} header_row must be a boolean.")
            entry["header_row"] = header_row
            style = block.get("style", "Table Grid")
            if not isinstance(style, str) or not style.strip():
                raise ValueError(f"block {index} style must be a non-empty string.")
            entry["style"] = style.strip()
            entry["rows"] = row_count
            entry["cols"] = col_count
            normalized.append(entry)
            continue
        text = block.get("text")
        if not isinstance(text, str):
            raise ValueError(f"block {index} text must be a string.")
        entry["text"] = text
        if block_type == "heading":
            level = block.get("level", 1)
            if type(level) is not int or not 1 <= level <= 9:
                raise ValueError(f"block {index} heading level must be an integer from 1 to 9.")
            entry["style_id"] = _style_id_for_name(block.get("style", f"Heading {level}"))
        elif block_type == "bullet":
            entry["style_id"] = _style_id_for_name(block.get("style", "List Bullet"))
        elif block_type == "numbered":
            entry["style_id"] = _style_id_for_name(block.get("style", "List Number"))
        elif block_type == "caption":
            entry["style_id"] = _style_id_for_name(block.get("style", "Caption"))
        elif block.get("style") is not None:
            entry["style_id"] = _style_id_for_name(block["style"])
        else:
            entry["style_id"] = None
        normalized.append(entry)
    return normalized


def append_blocks(blocks: Any) -> Dict[str, Any]:
    validated = _validate_blocks(blocks)
    app, doc = _get_active_doc(create_if_missing=True)
    app.Visible = True
    for block in validated:
        end_range = doc.Content
        end_range.Collapse(0)
        if block["type"] == "page_break":
            end_range.InsertBreak(word_presets.WD_PAGE_BREAK)
        elif block["type"] == "table":
            _insert_table_at_range(
                app,
                doc,
                end_range,
                block["rows"],
                block["cols"],
                block["data"],
                block["header_row"],
                block["style"],
                None,
                True,
            )
        else:
            existing_text = str(doc.Content.Text or "")
            if len(existing_text) > 1 and not existing_text.endswith("\r"):
                end_range.InsertAfter("\r")
                end_range.Collapse(0)
            end_range.InsertAfter(block["text"].replace("\r\n", "\n").replace("\n", "\r"))
            if block["style_id"] is not None:
                end_range.Style = block["style_id"]
            end_range.InsertAfter("\r")
    return {
        "status": "blocks_appended",
        "blocks": len(validated),
        "document": str(doc.Name),
    }


def _tool(name: str, description: str, properties: Dict[str, Any], required: Optional[List[str]] = None) -> Dict[str, Any]:
    return {
        "name": name,
        "description": description,
        "inputSchema": {
            "type": "object",
            "properties": properties,
            "required": required or [],
        },
    }


STR = {"type": "string"}
INT = {"type": "integer"}
BOOL = {"type": "boolean"}
NUM = {"type": "number"}
MARGINS_SCHEMA = {
    "type": "object",
    "properties": {side: NUM for side in ("top", "right", "bottom", "left")},
    "required": ["top", "right", "bottom", "left"],
    "additionalProperties": False,
}
LINE_SPACING_SCHEMA = {
    "oneOf": [
        {"type": "string", "enum": ["single", "1.5", "double"]},
        {"type": "number", "minimum": 0.5, "maximum": 5},
    ],
}
BUILTIN_STYLE_NAMES = sorted(STYLE_LABELS.values())

TOOLS = [
    _tool("get_word_status", "Check if Microsoft Word is running and inspect active and open documents.", {}),
    _tool("create_document", "Create a new blank document in Microsoft Word and bring it to focus.", {}),
    _tool("open_document", "Open an existing .docx or .doc file in Microsoft Word.", {"path": STR}, ["path"]),
    _tool("choose_document", "Show the native Word file picker and open the selected .doc or .docx document.", {}),
    _tool("save_document", "Save the active Word document, or Save As to .doc, .docx, or .pdf. Existing files require overwrite=true.", {"path": STR, "overwrite": BOOL}),
    _tool("read_document", "Read text content from the active Microsoft Word document.", {"max_chars": INT}),
    _tool("read_paragraphs", "Read numbered paragraphs, styles, and whether each paragraph is inside a table.", {"start_index": INT, "end_index": INT}),
    _tool("get_selection", "Get current cursor position and selected text in the active Word document.", {}),
    _tool("type_at_cursor", "Type text live at the current cursor position in Microsoft Word.", {"text": STR, "new_paragraph": BOOL}, ["text"]),
    _tool("append_paragraph", "Append a new paragraph at the end of the active Word document with an optional Word style.", {"text": STR, "style": STR}, ["text"]),
    _tool("insert_heading", "Insert a heading paragraph (level 1-9) at the end of the active Word document.", {"text": STR, "level": INT}, ["text"]),
    _tool("replace_text", "Find and replace text inside the active Word document.", {"find_text": STR, "replace_with": STR, "replace_all": BOOL, "match_case": BOOL, "whole_word": BOOL}, ["find_text", "replace_with"]),
    _tool("edit_paragraph", "Replace the text and optional style of a specific 1-based paragraph index. Table paragraphs require allow_table=true.", {"index": INT, "new_text": STR, "style": STR, "allow_table": BOOL}, ["index", "new_text"]),
    _tool("delete_paragraph", "Delete a specific 1-based paragraph. Table paragraphs require allow_table=true.", {"index": INT, "allow_table": BOOL}, ["index"]),
    _tool("format_selection", "Apply font formatting (bold, italic, underline, font_name, font_size) or paragraph alignment (left, center, right, justify) to the current selection.", {"bold": BOOL, "italic": BOOL, "underline": BOOL, "font_name": STR, "font_size": NUM, "alignment": STR}),
    _tool("insert_table", "Insert and optionally populate a Word table. Data rows must match cols; values are converted to strings.", {
        "rows": INT,
        "cols": INT,
        "data": {
            "oneOf": [
                {"type": "array", "items": {"type": "array", "items": {"type": ["string", "number", "boolean", "null"]}}},
                STR,
            ],
        },
        "header_row": BOOL,
        "style": STR,
        "col_widths_cm": {"type": "array", "items": NUM},
        "autofit": BOOL,
    }, ["rows", "cols"]),
    _tool("apply_report_template", "Apply a built-in report preset to page setup and paragraph styles. For academic_id, omit margins_cm to preserve current margins; ask the user about margins after creating the document, then use set_page_setup if needed.", {
        "preset": {"type": "string", "enum": ["academic_id", "academic_en", "business"]},
        "font_name": STR,
        "font_size": {"type": "number", "minimum": 6, "maximum": 72},
        "line_spacing": LINE_SPACING_SCHEMA,
        "margins_cm": MARGINS_SCHEMA,
        "justify": BOOL,
        "paper": {"type": "string", "enum": ["A4", "Letter"]},
    }, ["preset"]),
    _tool("append_blocks", "Append up to 100 prevalidated heading, paragraph, list, table, caption, and page-break blocks using Word ranges.", {
        "blocks": {
            "type": "array",
            "minItems": 1,
            "maxItems": 100,
            "items": {
                "type": "object",
                "properties": {
                    "type": {"type": "string", "enum": ["heading", "paragraph", "bullet", "numbered", "table", "page_break", "caption"]},
                    "text": STR,
                    "level": {"type": "integer", "minimum": 1, "maximum": 9},
                    "style": STR,
                    "data": {"type": "array", "items": {"type": "array", "items": {"type": ["string", "number", "boolean", "null"]}}},
                    "header_row": BOOL,
                },
                "required": ["type"],
                "additionalProperties": False,
            },
        },
    }, ["blocks"]),
    _tool("get_document_format", "Read page setup and formatting values for the active document and key built-in styles.", {}),
    _tool("set_page_setup", "Set paper size, orientation, and all four margins in every section.", {
        "paper": {"type": "string", "enum": ["A4", "Letter"]},
        "orientation": {"type": "string", "enum": ["portrait", "landscape"]},
        "margins_cm": MARGINS_SCHEMA,
    }, ["paper", "orientation", "margins_cm"]),
    _tool("configure_style", "Configure a built-in Word style by its invariant style ID, not a localized display name.", {
        "style": {"type": "string", "enum": BUILTIN_STYLE_NAMES},
        "font_name": STR,
        "font_size": {"type": "number", "minimum": 6, "maximum": 72},
        "bold": BOOL,
        "italic": BOOL,
        "align": {"type": "string", "enum": ["left", "center", "right", "justify"]},
        "line_spacing": LINE_SPACING_SCHEMA,
        "first_line_indent_cm": NUM,
        "space_before": NUM,
        "space_after": NUM,
    }, ["style"]),
    _tool("format_paragraph", "Format a numbered paragraph by Range, including alignment, spacing, and indentation.", {
        "index": {"type": "integer", "minimum": 1},
        "align": {"type": "string", "enum": ["left", "center", "right", "justify"]},
        "line_spacing": LINE_SPACING_SCHEMA,
        "first_line_indent_cm": NUM,
        "left_indent_cm": NUM,
        "hanging_indent_cm": NUM,
    }, ["index"]),
    _tool("insert_page_number", "Add or update page numbering in each section's header or footer.", {
        "position": {"type": "string", "enum": ["header", "footer"]},
        "align": {"type": "string", "enum": ["left", "center", "right"]},
        "start_at": {"type": "integer", "minimum": 1, "maximum": 32767},
    }),
    _tool("insert_toc", "Insert a table of contents from built-in heading styles at the document end.", {
        "upper_level": {"type": "integer", "minimum": 1, "maximum": 9},
        "lower_level": {"type": "integer", "minimum": 1, "maximum": 9},
    }),
    _tool("insert_page_break", "Insert a page break at the end of the active document using a collapsed Range.", {}),
    _tool("update_fields", "Update fields and tables of contents in the active Word document.", {}),
]


def tool_dispatch(name: str, args: Dict[str, Any]) -> Any:
    handlers = {
        "get_word_status": lambda: get_word_status(),
        "create_document": lambda: create_document(),
        "open_document": lambda: open_document(args["path"]),
        "choose_document": lambda: choose_document(),
        "save_document": lambda: save_document(args.get("path"), args.get("overwrite", False)),
        "read_document": lambda: read_document(args.get("max_chars", 20000)),
        "read_paragraphs": lambda: read_paragraphs(args.get("start_index", 1), args.get("end_index", 50)),
        "get_selection": lambda: get_selection(),
        "type_at_cursor": lambda: type_at_cursor(args["text"], args.get("new_paragraph", False)),
        "append_paragraph": lambda: append_paragraph(args["text"], args.get("style")),
        "insert_heading": lambda: insert_heading(args["text"], args.get("level", 1)),
        "replace_text": lambda: replace_text(
            args["find_text"],
            args["replace_with"],
            args.get("replace_all", False),
            args.get("match_case", False),
            args.get("whole_word", False),
        ),
        "edit_paragraph": lambda: edit_paragraph(
            args["index"], args["new_text"], args.get("style"), args.get("allow_table", False)
        ),
        "delete_paragraph": lambda: delete_paragraph(args["index"], args.get("allow_table", False)),
        "format_selection": lambda: format_selection(
            args.get("bold"),
            args.get("italic"),
            args.get("underline"),
            args.get("font_name"),
            args.get("font_size"),
            args.get("alignment"),
        ),
        "insert_table": lambda: insert_table(
            args["rows"],
            args["cols"],
            args.get("data"),
            args.get("header_row", False),
            args.get("style", "Table Grid"),
            args.get("col_widths_cm"),
            args.get("autofit", True),
        ),
        "apply_report_template": lambda: apply_report_template(
            args["preset"],
            args.get("font_name"),
            args.get("font_size"),
            args.get("line_spacing"),
            args.get("margins_cm"),
            args.get("justify"),
            args.get("paper"),
        ),
        "append_blocks": lambda: append_blocks(args["blocks"]),
        "get_document_format": lambda: get_document_format(),
        "set_page_setup": lambda: set_page_setup(
            args["paper"], args["orientation"], args["margins_cm"]
        ),
        "configure_style": lambda: configure_style(
            args["style"],
            args.get("font_name"),
            args.get("font_size"),
            args.get("bold"),
            args.get("italic"),
            args.get("align"),
            args.get("line_spacing"),
            args.get("first_line_indent_cm"),
            args.get("space_before"),
            args.get("space_after"),
        ),
        "format_paragraph": lambda: format_paragraph(
            args["index"],
            args.get("align"),
            args.get("line_spacing"),
            args.get("first_line_indent_cm"),
            args.get("left_indent_cm"),
            args.get("hanging_indent_cm"),
        ),
        "insert_page_number": lambda: insert_page_number(
            args.get("position", "footer"),
            args.get("align", "center"),
            args.get("start_at"),
        ),
        "insert_toc": lambda: insert_toc(
            args.get("upper_level", 1), args.get("lower_level", 3)
        ),
        "insert_page_break": lambda: insert_page_break(),
        "update_fields": lambda: update_fields(),
    }
    handler = handlers.get(name)
    if handler is None:
        raise ValueError(f"Unknown tool: {name}")
    return handler()


def send_message(message: Dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(message, separators=(",", ":"), ensure_ascii=False) + "\n")
    sys.stdout.flush()


def handle_request(request: Dict[str, Any]) -> None:
    method = request.get("method")
    request_id = request.get("id")
    params = request.get("params") or {}

    if method in ("initialize", "ping"):
        result = {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "word-mcp", "version": "1.0.0"},
        } if method == "initialize" else {}
        send_message({"jsonrpc": "2.0", "id": request_id, "result": result})
        return

    if method == "tools/list":
        send_message({"jsonrpc": "2.0", "id": request_id, "result": {"tools": TOOLS}})
        return

    if method == "tools/call":
        try:
            output = tool_dispatch(params.get("name", ""), params.get("arguments") or {})
            text = output if isinstance(output, str) else json.dumps(output, ensure_ascii=False)
            send_message({
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "content": [{"type": "text", "text": text}],
                    "structuredContent": {"result": output},
                },
            })
        except Exception as error:
            send_message({
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {"code": -32603, "message": str(error)},
            })
        return

    if method == "notifications/initialized":
        return

    send_message({
        "jsonrpc": "2.0",
        "id": request_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    })


if __name__ == "__main__":
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    for line in sys.stdin:
        stripped = line.strip()
        if not stripped:
            continue
        try:
            request = json.loads(stripped)
        except json.JSONDecodeError:
            continue
        if isinstance(request, dict):
            handle_request(request)
