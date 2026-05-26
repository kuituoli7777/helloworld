from __future__ import annotations

from dataclasses import dataclass, field


RISKY_REPLACEMENTS = {
    "最强": "较强",
    "第一": "靠前",
    "全网最低": "价格有吸引力",
    "百分百": "较高概率",
    "永久有效": "在有效期内",
    "必买": "可以重点考虑",
    "闭眼买": "建议核对后再决定",
}


@dataclass(frozen=True)
class ComplianceResult:
    risk_terms_found: list[str] = field(default_factory=list)
    replacements: list[str] = field(default_factory=list)


def sanitize_text(text: str) -> tuple[str, ComplianceResult]:
    sanitized = text
    found: list[str] = []
    replacements: list[str] = []
    for risky, safe in RISKY_REPLACEMENTS.items():
        if risky in sanitized:
            found.append(risky)
            replacements.append(f"{risky} -> {safe}")
            sanitized = sanitized.replace(risky, safe)
    return sanitized, ComplianceResult(risk_terms_found=found, replacements=replacements)
