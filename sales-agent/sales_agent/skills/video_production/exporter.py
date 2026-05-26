from __future__ import annotations

import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from sales_agent.schemas.deck import DeckPlan, SlidePlan


class SlideExporter:
    def export(self, deck_pptx: Path, deck_plan: DeckPlan, output_dir: Path) -> list[Path]:
        raise NotImplementedError


class DeckPlanImageExporter(SlideExporter):
    """Fallback exporter that renders simple editable-plan pages to PNG."""

    def export(self, deck_pptx: Path, deck_plan: DeckPlan, output_dir: Path) -> list[Path]:
        output_dir.mkdir(parents=True, exist_ok=True)
        size = (1080, 1920) if deck_plan.aspect_ratio == "9:16" else (1920, 1080)
        paths: list[Path] = []
        for slide in deck_plan.slides:
            image = self._render_slide(slide, deck_plan, size)
            path = output_dir / f"slide_{slide.slide_index:02d}.png"
            image.save(path)
            paths.append(path)
        return paths

    def _render_slide(self, slide: SlidePlan, deck_plan: DeckPlan, size: tuple[int, int]) -> Image.Image:
        width, height = size
        image = Image.new("RGB", size, "white")
        draw = ImageDraw.Draw(image)
        accent = (30, 107, 122)
        text = (31, 41, 51)
        muted = (82, 97, 107)
        margin = int(width * 0.07)
        title_font = _font(56 if width > height else 48, bold=True)
        message_font = _font(34 if width > height else 30)
        body_font = _font(30 if width > height else 28)
        small_font = _font(20)

        draw.rectangle([(0, 0), (width, height)], fill=(247, 249, 251))
        draw.rectangle([(0, 0), (width, 18)], fill=accent)
        draw.text((margin, int(height * 0.06)), slide.title, fill=text, font=title_font)
        draw.text((margin, int(height * 0.15)), _wrap(slide.main_message, 26 if width < height else 42), fill=accent, font=message_font)

        y = int(height * 0.27)
        for bullet in slide.bullets[:6]:
            wrapped = textwrap.wrap(bullet, width=24 if width < height else 42)
            draw.text((margin, y), "•", fill=accent, font=body_font)
            for line in wrapped:
                draw.text((margin + 40, y), line, fill=text, font=body_font)
                y += int(body_font.size * 1.35)
            y += int(body_font.size * 0.4)

        if slide.visual_suggestion:
            draw.rounded_rectangle(
                [(margin, height - int(height * 0.18)), (width - margin, height - int(height * 0.08))],
                radius=18,
                outline=accent,
                width=3,
            )
            draw.text((margin + 24, height - int(height * 0.15)), f"Visual: {slide.visual_suggestion}", fill=muted, font=small_font)

        draw.text((margin, height - 48), f"{slide.slide_index}/{deck_plan.slide_count}", fill=muted, font=small_font)
        return image


def _font(size: int, bold: bool = False):
    candidates = [
        "C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def _wrap(text: str, width: int) -> str:
    return "\n".join(textwrap.wrap(text, width=width)) or text
