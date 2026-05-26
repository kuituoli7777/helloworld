from __future__ import annotations

from dataclasses import dataclass

from sales_agent.llm_providers.base import BaseLLMProvider
from sales_agent.schemas.config import ProductConfig
from sales_agent.schemas.research import ResearchOutput, SpecField
from sales_agent.skills.sales_copywriting.compliance import ComplianceResult, sanitize_text


STYLE_LABELS = {
    "rational_review": "理性测评型",
    "hard_sell": "强转化导购型",
    "lifestyle_seeding": "种草体验型",
    "comparison_decision": "对比决策型",
}


@dataclass(frozen=True)
class CopywritingInput:
    config: ProductConfig
    research: ResearchOutput
    comparison_rows: list[dict[str, str]]


@dataclass(frozen=True)
class CopywritingResult:
    article: str
    video_script: str
    compliance_notes: str


class Copywriter:
    def write(self, data: CopywritingInput) -> CopywritingResult:
        raise NotImplementedError


class LLMCopywriter(Copywriter):
    """LLM-backed writer with template fallback."""

    def __init__(self, provider: BaseLLMProvider, fallback: Copywriter | None = None):
        self.provider = provider
        self.fallback = fallback or TemplateCopywriter()

    def write(self, data: CopywritingInput) -> CopywritingResult:
        try:
            payload = self.provider.generate_json(
                prompt=_copywriting_prompt(),
                context={
                    "task": "sales_copywriting",
                    "config": data.config.model_dump(),
                    "research": data.research.model_dump(),
                    "comparison_rows": data.comparison_rows,
                },
                schema=_copywriting_schema(),
            )
            result = _result_from_payload(payload)
            if result:
                article, article_policy = sanitize_text(result.article)
                script, script_policy = sanitize_text(result.video_script)
                notes = _append_policy_notes(result.compliance_notes, [article_policy, script_policy])
                return CopywritingResult(article=article, video_script=script, compliance_notes=notes)
        except Exception:
            pass
        return self.fallback.write(data)


class TemplateCopywriter(Copywriter):
    def write(self, data: CopywritingInput) -> CopywritingResult:
        article_raw = self._build_article(data)
        script_raw = self._build_video_script(data)
        article, article_policy = sanitize_text(article_raw)
        script, script_policy = sanitize_text(script_raw)
        notes = self._build_compliance_notes(data, [article_policy, script_policy])
        return CopywritingResult(article=article, video_script=script, compliance_notes=notes)

    def _build_article(self, data: CopywritingInput) -> str:
        research = data.research
        config = data.config
        style = _style(config)
        points = _selling_points(research)
        weaknesses = _weaknesses(research)

        return f"""# {research.product_name}选购建议：先看场景，再看参数

## 开场 Hook
如果你正在为{research.target_audience}挑选产品，{research.product_name}可以进入备选清单，但建议先核对关键参数和实际价格。

## 用户痛点
这类用户通常关注使用场景是否匹配、参数是否透明、和竞品相比是否值得多花预算。对还没有充分来源支持的信息，需要谨慎看待。

## 产品定位
从现有资料看，{research.product_name}属于 {research.product_category} 类产品，面向{research.target_audience}。当前写作风格为{STYLE_LABELS.get(style, style)}。

## 核心卖点一
{points[0]}

## 核心卖点二
{points[1]}

## 核心卖点三
{points[2]}

## 竞品对比
已配置竞品：{_competitor_text(research)}。建议重点比较价格、核心配置、电池/续航、充电和实际使用场景。当前对比结论只基于 `comparison.csv` 和 `research.json`，不额外新增参数。

## 适合人群
适合正在寻找{research.product_category}，并且愿意根据来源核验参数的用户。{_spec_sentence("price_range", research.specs["price_range"])} {_spec_sentence("battery", research.specs["battery"])}

## 不适合人群
{weaknesses[0]} 如果你需要已经完全确认的价格、售后或长期体验结论，建议等待更多可靠来源。

## 购买建议
先核对来源中的价格、核心规格和售后政策，再结合自己的使用场景判断。{_spec_sentence("chipset", research.specs["chipset"])} {_spec_sentence("charging", research.specs["charging"])}

## 行动召唤
可以先保存这份结构化对比，再去官方渠道或可信渠道确认参数后做决定。
"""

    def _build_video_script(self, data: CopywritingInput) -> str:
        research = data.research
        writing = data.config.writing
        style = STYLE_LABELS.get(_style(data.config), _style(data.config))
        segments = [
            ("开场 Hook", 10, f"如果你正在看{research.product_name}，先别急着下单，先用一分钟看它适不适合你的场景。", "产品图或封面页", "cover"),
            ("用户痛点", 12, f"对{research.target_audience}来说，最重要的是参数透明、场景匹配，还有和竞品相比值不值。", "痛点关键词", "pain_point"),
            ("核心卖点", 24, "从现有资料看，" + "；".join(_selling_points(research)[:3]), "卖点三段式", "selling_points"),
            ("竞品对比", 18, f"目前已配置竞品：{_competitor_text(research)}。对比时建议重点看价格、核心规格和真实使用场景。", "对比表", "comparison"),
            ("购买建议", 16, "如果你能接受仍需核验的字段，可以继续看官方价格和售后；如果关键参数还不清楚，建议先收藏对比，等确认后再决定。", "购买建议页", "buying_advice"),
            ("行动召唤", 10, "这份内容适合当作初筛清单，最终下单前请再核对官方信息。", "CTA 页", "cta"),
        ]
        lines = [
            "# 视频口播稿",
            "",
            "## 视频信息",
            f"- 目标时长: {writing.duration_seconds} 秒",
            f"- 目标平台: {writing.platform}",
            f"- 风格: {style}",
            f"- 目标用户: {research.target_audience}",
            "",
            "## 分段脚本",
        ]
        for section, seconds, voiceover, visual, slide_hint in segments:
            lines.extend(
                [
                    "",
                    f"- section: {section}",
                    f"- estimated_seconds: {seconds}",
                    f"- voiceover: {voiceover}",
                    f"- visual_suggestion: {visual}",
                    f"- slide_hint: {slide_hint}",
                ]
            )
        lines.append("")
        return "\n".join(lines)

    def _build_compliance_notes(self, data: CopywritingInput, policy_results: list[ComplianceResult]) -> str:
        risky = sorted({item for result in policy_results for item in result.risk_terms_found})
        replacements = [item for result in policy_results for item in result.replacements]
        unverified = _unverified_specs(data.research)
        lines = [
            "# 合规检查",
            "",
            "## 风险词检查",
            _list_or_none(risky),
            "",
            "## 绝对化表达检查",
            _list_or_none(replacements),
            "",
            "## 未证实承诺检查",
            _list_or_none(unverified),
            "",
            "## 建议替换表达",
            "- 使用“从现有资料看”“建议核对官方信息”“可以作为备选”替代确定性承诺。",
            "- low 或 unknown 置信度字段不得写成已确认事实。",
            "",
        ]
        return "\n".join(lines)


def _copywriting_prompt() -> str:
    return (
        "Write sales copy using only the facts in research.json and comparison.csv. "
        "Return JSON with article, video_script, and compliance_notes."
    )


def _copywriting_schema() -> dict:
    return {
        "type": "object",
        "properties": {
            "article": {"type": "string"},
            "video_script": {"type": "string"},
            "compliance_notes": {"type": "string"},
        },
        "required": ["article", "video_script", "compliance_notes"],
    }


def _result_from_payload(payload: dict) -> CopywritingResult | None:
    article = payload.get("article")
    video_script = payload.get("video_script")
    compliance_notes = payload.get("compliance_notes")
    if not all(isinstance(value, str) and value.strip() for value in [article, video_script, compliance_notes]):
        return None
    return CopywritingResult(article=article, video_script=video_script, compliance_notes=compliance_notes)


def _append_policy_notes(notes: str, policy_results: list[ComplianceResult]) -> str:
    replacements = [item for result in policy_results for item in result.replacements]
    if not replacements:
        return notes
    return notes.rstrip() + "\n\n## 自动替换记录\n" + "\n".join(f"- {item}" for item in replacements) + "\n"


def _style(config: ProductConfig) -> str:
    return config.writing.style or config.style


def _selling_points(research: ResearchOutput) -> list[str]:
    points = [item.point for item in research.selling_points[:3]]
    fallback_fields = ["price_range", "battery", "charging", "chipset"]
    for field in fallback_fields:
        if len(points) >= 3:
            break
        points.append(_spec_sentence(field, research.specs[field]))
    while len(points) < 3:
        points.append("当前资料仍有限，建议把它作为备选，并继续核对来源。")
    return points


def _weaknesses(research: ResearchOutput) -> list[str]:
    if research.weaknesses:
        return [item.point for item in research.weaknesses]
    if research.unknown_fields:
        return [f"仍有字段未确认：{', '.join(research.unknown_fields)}。"]
    return ["当前未发现可靠来源支持的明确缺点，仍建议查看更多真实评测。"]


def _spec_sentence(label: str, spec: SpecField) -> str:
    if spec.value == "unknown" or spec.confidence == "unknown":
        return f"{label} 暂未在来源中确认。"
    if spec.confidence == "low" or spec.needs_review:
        return f"{label} 从现有资料看可能为 {spec.value}，建议核对来源。"
    return f"{label} 来源显示为 {spec.value}。"


def _competitor_text(research: ResearchOutput) -> str:
    return "、".join(research.competitors) if research.competitors else "暂无明确竞品"


def _unverified_specs(research: ResearchOutput) -> list[str]:
    items = []
    for name, spec in research.specs.items():
        if spec.value == "unknown" or spec.confidence in {"unknown", "low"} or spec.needs_review:
            items.append(f"{name}: {spec.value}")
    return items


def _list_or_none(items: list[str]) -> str:
    if not items:
        return "- 未发现。"
    return "\n".join(f"- {item}" for item in items)
