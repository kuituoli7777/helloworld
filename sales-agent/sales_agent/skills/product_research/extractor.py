from __future__ import annotations

import re
from dataclasses import dataclass

from sales_agent.llm_providers.base import BaseLLMProvider
from sales_agent.schemas.research import EvidenceItem, SpecField


SPEC_FIELDS = [
    "price_range",
    "chipset",
    "screen",
    "camera",
    "battery",
    "charging",
    "weight",
    "storage_options",
]


@dataclass(frozen=True)
class SourceDocument:
    source_id: str
    text: str
    url: str = ""


@dataclass
class ExtractedResearch:
    specs: dict[str, SpecField]
    selling_points: list[EvidenceItem]
    weaknesses: list[EvidenceItem]


class ResearchExtractor:
    def extract(self, documents: list[SourceDocument]) -> ExtractedResearch:
        raise NotImplementedError


class LLMResearchExtractor(ResearchExtractor):
    """LLM-backed extractor with deterministic fallback."""

    def __init__(self, provider: BaseLLMProvider, fallback: ResearchExtractor | None = None):
        self.provider = provider
        self.fallback = fallback or MockResearchExtractor()

    def extract(self, documents: list[SourceDocument]) -> ExtractedResearch:
        try:
            payload = self.provider.generate_json(
                prompt=_research_prompt(),
                context={
                    "task": "product_research",
                    "documents": [document.__dict__ for document in documents],
                    "spec_fields": SPEC_FIELDS,
                },
                schema=_research_schema(),
            )
            extracted = _extracted_from_payload(payload)
            if _has_useful_data(extracted):
                return extracted
        except Exception:
            pass
        return self.fallback.extract(documents)

    def extract_by_document(self, document: SourceDocument) -> ExtractedResearch:
        return self.extract([document])


class MockResearchExtractor(ResearchExtractor):
    """Conservative deterministic extractor used as local fallback."""

    FIELD_PATTERNS = {
        "price_range": [
            r"(?:price|售价|价格|起售价|到手价)[^\n。；;:：]{0,12}[:：]?\s*([¥￥]?\s?\d{3,6}(?:\s?[-~到]\s?[¥￥]?\d{3,6})?\s?(?:元|RMB|CNY)?)",
            r"([¥￥]\s?\d{3,6}(?:\s?[-~]\s?[¥￥]?\d{3,6})?)",
        ],
        "chipset": [
            r"((?:Snapdragon|骁龙|Dimensity|天玑|Apple\s?A|Kirin|麒麟|Exynos|自研)[^\n。；;]{0,36})",
            r"(?:chipset|processor|处理器|芯片)[:：]?\s*([^\n。；;]{2,40})",
        ],
        "screen": [
            r"([^\n。；;]{0,24}(?:inch|英寸|OLED|AMOLED|LCD|Hz|刷新率|屏幕)[^\n。；;]{0,36})",
            r"(?:screen|display|屏幕)[:：]?\s*([^\n。；;]{2,60})",
        ],
        "camera": [
            r"([^\n。；;]{0,24}(?:MP|万像素|camera|摄像头|主摄)[^\n。；;]{0,42})",
        ],
        "battery": [
            r"([0-9]{3,5}\s?mAh[^\n。；;]{0,24})",
            r"(?:battery|电池|续航)[:：]?\s*([^\n。；;]{2,50})",
        ],
        "charging": [
            r"([0-9]{1,3}\s?W[^\n。；;]{0,24}(?:charging|charge|快充|充电)?)",
            r"(?:charging|charge|快充|充电)[:：]?\s*([^\n。；;]{2,40})",
        ],
        "weight": [
            r"([0-9]{1,4}\s?g\b)",
            r"(?:weight|重量)[:：]?\s*([^\n。；;]{2,30})",
        ],
        "storage_options": [
            r"((?:[0-9]{2,4}\s?GB|[0-9]\s?TB)(?:\s?[/,+和]\s?(?:[0-9]{2,4}\s?GB|[0-9]\s?TB))?[^\n。；;]{0,24})",
            r"(?:storage|存储|容量)[:：]?\s*([^\n。；;]{2,50})",
        ],
    }

    def extract(self, documents: list[SourceDocument]) -> ExtractedResearch:
        merged = {field: SpecField() for field in SPEC_FIELDS}
        selling_points: list[EvidenceItem] = []
        weaknesses: list[EvidenceItem] = []

        for document in documents:
            extracted = self.extract_by_document(document)
            for field, value in extracted.specs.items():
                if merged[field].value == "unknown" and value.value != "unknown":
                    merged[field] = value
            selling_points.extend(extracted.selling_points)
            weaknesses.extend(extracted.weaknesses)

        return ExtractedResearch(merged, selling_points[:5], weaknesses[:5])

    def extract_by_document(self, document: SourceDocument) -> ExtractedResearch:
        source = document.url or document.source_id
        specs = {field: SpecField() for field in SPEC_FIELDS}
        for field in SPEC_FIELDS:
            value = self._extract_field(document.text, field)
            if value:
                specs[field] = SpecField(value=value, source=source, confidence="medium", needs_review=False)

        return ExtractedResearch(
            specs=specs,
            selling_points=self._extract_evidence(document.text, source, positive=True),
            weaknesses=self._extract_evidence(document.text, source, positive=False),
        )

    def _extract_field(self, text: str, field: str) -> str | None:
        for pattern in self.FIELD_PATTERNS[field]:
            match = re.search(pattern, text, flags=re.IGNORECASE)
            if match:
                return self._clean(match.group(1))
        return None

    def _extract_evidence(self, text: str, source: str, positive: bool) -> list[EvidenceItem]:
        positive_keywords = ["卖点", "亮点", "优势", "适合", "支持", "selling point"]
        negative_keywords = ["缺点", "不足", "短板", "不适合", "weakness"]
        keywords = positive_keywords if positive else negative_keywords
        items: list[EvidenceItem] = []
        for sentence in re.split(r"[\n。.!?]", text):
            lower = sentence.lower()
            if positive and any(keyword.lower() in lower for keyword in negative_keywords):
                continue
            if any(keyword.lower() in lower for keyword in keywords):
                cleaned = self._clean(sentence)
                if cleaned:
                    items.append(EvidenceItem(point=cleaned[:80], evidence=cleaned, source=source, confidence="low"))
        return items

    def _clean(self, value: str) -> str:
        return re.sub(r"\s+", " ", value).strip(" :：,，;；.-")


def _research_prompt() -> str:
    return (
        "Extract product research facts from the provided sources. "
        "Do not invent facts. Unknown fields must remain unknown. "
        "Return JSON matching the requested schema."
    )


def _research_schema() -> dict:
    return {
        "type": "object",
        "properties": {
            "specs": {"type": "object"},
            "selling_points": {"type": "array"},
            "weaknesses": {"type": "array"},
        },
    }


def _extracted_from_payload(payload: dict) -> ExtractedResearch:
    specs_payload = payload.get("specs") if isinstance(payload, dict) else {}
    specs = {field: SpecField() for field in SPEC_FIELDS}
    if isinstance(specs_payload, dict):
        for field in SPEC_FIELDS:
            value = specs_payload.get(field)
            if isinstance(value, dict):
                specs[field] = SpecField.model_validate(value)
            elif isinstance(value, str) and value:
                specs[field] = SpecField(value=value, confidence="low", needs_review=True)
    return ExtractedResearch(
        specs=specs,
        selling_points=_evidence_list(payload.get("selling_points", [])),
        weaknesses=_evidence_list(payload.get("weaknesses", [])),
    )


def _evidence_list(items) -> list[EvidenceItem]:
    evidence: list[EvidenceItem] = []
    if not isinstance(items, list):
        return evidence
    for item in items:
        if isinstance(item, dict):
            try:
                evidence.append(EvidenceItem.model_validate(item))
            except ValueError:
                continue
    return evidence


def _has_useful_data(extracted: ExtractedResearch) -> bool:
    return any(spec.value != "unknown" for spec in extracted.specs.values()) or bool(extracted.selling_points or extracted.weaknesses)
