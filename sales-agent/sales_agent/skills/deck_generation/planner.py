from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass
from pathlib import Path

from sales_agent.schemas.config import ProductConfig
from sales_agent.schemas.deck import DeckPlan, SlidePlan
from sales_agent.schemas.research import ResearchOutput, SpecField


@dataclass(frozen=True)
class DeckInputs:
    config: ProductConfig
    research: ResearchOutput
    comparison_rows: list[dict[str, str]]
    article_md: str
    video_script_md: str


class DeckPlanner:
    def plan(self, inputs: DeckInputs) -> DeckPlan:
        config = inputs.config
        research = inputs.research
        deck_config = config.deck
        target_count = deck_config.slide_count or config.slide_count
        slides = self._base_slides(inputs)

        if target_count < len(slides):
            slides = slides[: max(1, target_count - 1)] + [slides[-1]]
        elif target_count > len(slides):
            while len(slides) < target_count:
                slides.insert(-1, self._extra_selling_slide(len(slides) + 1, research))

        slides = [slide.model_copy(update={"slide_index": index}) for index, slide in enumerate(slides, start=1)]
        return DeckPlan(
            product_name=research.product_name,
            theme=deck_config.theme or config.theme,
            aspect_ratio=deck_config.aspect_ratio or config.aspect_ratio,
            slide_count=len(slides),
            slides=slides,
        )

    def _base_slides(self, inputs: DeckInputs) -> list[SlidePlan]:
        research = inputs.research
        specs = research.specs
        selling_points = _selling_points(research)
        weaknesses = _weaknesses(research)
        source_refs = research.source_urls
        article_hook = _section_text(inputs.article_md, "开场 Hook") or f"{research.product_name}是否适合你，先看场景和参数。"

        return [
            SlidePlan(
                slide_index=1,
                layout_type="cover",
                title=research.product_name,
                main_message=selling_points[0],
                bullets=[article_hook[:80]],
                speaker_notes=f"这页介绍{research.product_name}，核心信息是：{selling_points[0]}",
                visual_suggestion="产品主视觉或简洁占位图",
                data_sources=source_refs,
            ),
            SlidePlan(
                slide_index=2,
                layout_type="pain_point",
                title="为什么需要先看清楚",
                main_message="场景、参数和预算共同决定是否值得买",
                bullets=[
                    "使用场景是否匹配",
                    "关键参数是否有来源",
                    "和竞品相比是否有明显取舍",
                ],
                speaker_notes=f"对{research.target_audience}来说，先看痛点和使用场景，再看参数更稳妥。",
                visual_suggestion="痛点关键词列表",
                data_sources=source_refs,
            ),
            SlidePlan(
                slide_index=3,
                layout_type="specs",
                title="核心参数",
                main_message="只展示 research.json 中已有的信息",
                bullets=[
                    _spec_line("价格", specs["price_range"]),
                    _spec_line("芯片", specs["chipset"]),
                    _spec_line("电池/续航", specs["battery"]),
                    _spec_line("充电", specs["charging"]),
                    _spec_line("重量", specs["weight"]),
                ],
                speaker_notes="这一页展示核心参数。unknown 或低置信度字段需要继续核对来源。",
                visual_suggestion="参数卡片或参数表",
                data_sources=source_refs,
            ),
            SlidePlan(
                slide_index=4,
                layout_type="selling_point",
                title="卖点一：场景匹配",
                main_message=selling_points[0],
                bullets=[selling_points[0], _spec_line("电池/续航", specs["battery"])],
                speaker_notes=f"第一个卖点围绕真实使用场景展开：{selling_points[0]}",
                visual_suggestion="通勤、办公、学习场景占位图",
                data_sources=source_refs,
            ),
            SlidePlan(
                slide_index=5,
                layout_type="selling_point",
                title="卖点二：关键配置",
                main_message=selling_points[1],
                bullets=[selling_points[1], _spec_line("芯片", specs["chipset"]), _spec_line("充电", specs["charging"])],
                speaker_notes=f"第二个卖点强调配置，但只引用已有来源：{selling_points[1]}",
                visual_suggestion="配置亮点列表",
                data_sources=source_refs,
            ),
            SlidePlan(
                slide_index=6,
                layout_type="comparison",
                title="竞品对比",
                main_message="用表格看清楚主要差异",
                bullets=["价格", "核心配置", "电池/续航", "充电", "卖点"],
                speaker_notes="这一页基于 comparison.csv 生成表格，便于横向对比。",
                visual_suggestion="可编辑对比表格",
                data_sources=source_refs,
            ),
            SlidePlan(
                slide_index=7,
                layout_type="audience",
                title="适合与不适合",
                main_message="不是所有人都适合",
                bullets=[
                    f"适合：{research.target_audience}",
                    f"不适合：{weaknesses[0]}",
                    "需要完全确认参数的人，应先核对官方或可信来源",
                ],
                speaker_notes="这一页说明适合人群和不适合人群，避免过度承诺。",
                visual_suggestion="适合/不适合双栏",
                data_sources=source_refs,
            ),
            SlidePlan(
                slide_index=8,
                layout_type="buying_advice",
                title="购买建议",
                main_message="先核对来源，再决定是否下单",
                bullets=[
                    _spec_line("价格", specs["price_range"]),
                    "核对售后、版本和真实到手价",
                    "把 unknown 和 conflict 字段作为人工审核重点",
                ],
                speaker_notes="购买建议保持保守：先看价格和售后，再结合自己的使用场景决定。",
                visual_suggestion="决策清单",
                data_sources=source_refs,
            ),
            SlidePlan(
                slide_index=9,
                layout_type="cta",
                title="下一步",
                main_message="保存对比，理性决策",
                bullets=["收藏参数表", "核对官方信息", "需要时再咨询购买建议"],
                speaker_notes="最后引导用户保存对比，并在下单前核对官方信息。",
                visual_suggestion="CTA 按钮占位",
                data_sources=source_refs,
            ),
        ]

    def _extra_selling_slide(self, slide_index: int, research: ResearchOutput) -> SlidePlan:
        point = _selling_points(research)[2]
        return SlidePlan(
            slide_index=slide_index,
            layout_type="selling_point",
            title="补充卖点",
            main_message=point,
            bullets=[point],
            speaker_notes=f"补充说明一个需要用户关注的卖点：{point}",
            visual_suggestion="补充卖点占位图",
            data_sources=research.source_urls,
        )


def load_deck_inputs(product_dir: Path, config: ProductConfig) -> DeckInputs:
    return load_deck_inputs_from_paths(
        config=config,
        research_path=product_dir / "research.json",
        comparison_path=product_dir / "comparison.csv",
        article_path=product_dir / "article.md",
        video_script_path=product_dir / "video_script.md",
    )


def load_deck_inputs_from_paths(
    config: ProductConfig,
    research_path: Path,
    comparison_path: Path,
    article_path: Path,
    video_script_path: Path,
) -> DeckInputs:
    research = ResearchOutput.model_validate(json.loads(research_path.read_text(encoding="utf-8")))
    article_md = article_path.read_text(encoding="utf-8")
    video_script_md = video_script_path.read_text(encoding="utf-8")
    with comparison_path.open("r", encoding="utf-8-sig", newline="") as file:
        comparison_rows = list(csv.DictReader(file))
    return DeckInputs(config, research, comparison_rows, article_md, video_script_md)


def _selling_points(research: ResearchOutput) -> list[str]:
    points = [item.point for item in research.selling_points[:3]]
    for field in ["battery", "charging", "chipset", "price_range"]:
        if len(points) >= 3:
            break
        points.append(_spec_line(field, research.specs[field]))
    while len(points) < 3:
        points.append("当前资料有限，建议继续核对来源。")
    return points


def _weaknesses(research: ResearchOutput) -> list[str]:
    if research.weaknesses:
        return [item.point for item in research.weaknesses]
    if research.unknown_fields:
        return [f"仍有字段未确认：{', '.join(research.unknown_fields)}"]
    return ["暂未发现来源充分的明确缺点"]


def _spec_line(label: str, spec: SpecField) -> str:
    if spec.value == "unknown" or spec.confidence == "unknown":
        return f"{label}: unknown，需人工核对"
    if spec.needs_review or spec.confidence == "low":
        return f"{label}: {spec.value}，需人工核对"
    return f"{label}: {spec.value}"


def _section_text(markdown: str, heading: str) -> str:
    pattern = rf"##\s+{re.escape(heading)}\s*(.*?)(?=\n##\s+|\Z)"
    match = re.search(pattern, markdown, flags=re.S)
    if not match:
        return ""
    return re.sub(r"\s+", " ", match.group(1)).strip()
