from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt

from sales_agent.schemas.deck import DeckPlan, SlidePlan


THEMES = {
    "clean_tech": {
        "bg": "F7F9FB",
        "accent": "1E6B7A",
        "text": "1F2933",
        "muted": "52616B",
    },
    "warm_minimal": {
        "bg": "FBF8F3",
        "accent": "A45C40",
        "text": "242424",
        "muted": "6B625C",
    },
}


def build_pptx(path: Path, deck_plan: DeckPlan, comparison_rows: list[dict[str, str]]) -> None:
    prs = Presentation()
    _set_size(prs, deck_plan.aspect_ratio)
    theme = THEMES.get(deck_plan.theme, THEMES["clean_tech"])
    blank = prs.slide_layouts[6]

    for slide_plan in deck_plan.slides:
        slide = prs.slides.add_slide(blank)
        _add_background(slide, prs, theme)
        if slide_plan.layout_type == "comparison":
            _add_standard_header(slide, prs, slide_plan, theme)
            _add_comparison_table(slide, prs, comparison_rows, theme)
        else:
            _add_text_slide(slide, prs, slide_plan, theme)
        _add_speaker_notes(slide, slide_plan.speaker_notes)

    prs.save(path)


def _set_size(prs: Presentation, aspect_ratio: str) -> None:
    if aspect_ratio == "9:16":
        prs.slide_width = Inches(7.5)
        prs.slide_height = Inches(13.333)
    else:
        prs.slide_width = Inches(13.333)
        prs.slide_height = Inches(7.5)


def _add_background(slide, prs: Presentation, theme: dict[str, str]) -> None:
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = _rgb(theme["bg"])
    shape.line.fill.background()


def _add_text_slide(slide, prs: Presentation, slide_plan: SlidePlan, theme: dict[str, str]) -> None:
    _add_standard_header(slide, prs, slide_plan, theme)
    top = Inches(2.4)
    width = prs.slide_width - Inches(1.2)
    bullet_box = slide.shapes.add_textbox(Inches(0.6), top, width, prs.slide_height - top - Inches(1.0))
    frame = bullet_box.text_frame
    frame.word_wrap = True
    frame.clear()
    for bullet in slide_plan.bullets or [slide_plan.main_message]:
        paragraph = frame.add_paragraph()
        paragraph.text = bullet
        paragraph.level = 0
        paragraph.font.size = Pt(18 if prs.slide_width > prs.slide_height else 16)
        paragraph.font.color.rgb = _rgb(theme["text"])

    if slide_plan.visual_suggestion:
        footer = slide.shapes.add_textbox(Inches(0.6), prs.slide_height - Inches(0.7), width, Inches(0.3))
        footer.text_frame.text = f"Visual: {slide_plan.visual_suggestion}"
        footer.text_frame.paragraphs[0].font.size = Pt(9)
        footer.text_frame.paragraphs[0].font.color.rgb = _rgb(theme["muted"])


def _add_standard_header(slide, prs: Presentation, slide_plan: SlidePlan, theme: dict[str, str]) -> None:
    margin = Inches(0.6)
    title_box = slide.shapes.add_textbox(margin, Inches(0.45), prs.slide_width - margin * 2, Inches(0.65))
    title_box.text_frame.text = slide_plan.title
    title_box.text_frame.paragraphs[0].font.size = Pt(28 if prs.slide_width > prs.slide_height else 24)
    title_box.text_frame.paragraphs[0].font.bold = True
    title_box.text_frame.paragraphs[0].font.color.rgb = _rgb(theme["text"])

    message_box = slide.shapes.add_textbox(margin, Inches(1.25), prs.slide_width - margin * 2, Inches(0.8))
    message_box.text_frame.text = slide_plan.main_message
    message_box.text_frame.word_wrap = True
    message_box.text_frame.paragraphs[0].font.size = Pt(17 if prs.slide_width > prs.slide_height else 15)
    message_box.text_frame.paragraphs[0].font.color.rgb = _rgb(theme["accent"])


def _add_comparison_table(slide, prs: Presentation, rows: list[dict[str, str]], theme: dict[str, str]) -> None:
    headers = ["product_name", "price_range", "chipset", "battery", "charging", "needs_review"]
    table_rows = rows or [{key: "unknown" for key in headers}]
    height = Inches(3.5 if prs.slide_width > prs.slide_height else 5.8)
    table_shape = slide.shapes.add_table(
        len(table_rows) + 1,
        len(headers),
        Inches(0.35),
        Inches(2.45),
        prs.slide_width - Inches(0.7),
        height,
    )
    table = table_shape.table
    for col_index, header in enumerate(headers):
        cell = table.cell(0, col_index)
        cell.text = header
        cell.text_frame.paragraphs[0].font.bold = True
        cell.text_frame.paragraphs[0].font.size = Pt(9)
        cell.fill.solid()
        cell.fill.fore_color.rgb = _rgb(theme["accent"])
        cell.text_frame.paragraphs[0].font.color.rgb = _rgb("FFFFFF")
    for row_index, row in enumerate(table_rows, start=1):
        for col_index, header in enumerate(headers):
            cell = table.cell(row_index, col_index)
            cell.text = row.get(header, "unknown")[:80]
            cell.text_frame.paragraphs[0].font.size = Pt(8)
            cell.text_frame.paragraphs[0].font.color.rgb = _rgb(theme["text"])


def _add_speaker_notes(slide, notes: str) -> None:
    notes_slide = slide.notes_slide
    text_frame = notes_slide.notes_text_frame
    text_frame.text = notes


def _rgb(hex_value: str):
    from pptx.dml.color import RGBColor

    value = hex_value.lstrip("#")
    return RGBColor(int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16))
