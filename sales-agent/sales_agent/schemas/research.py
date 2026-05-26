from typing import Literal

from pydantic import BaseModel, Field


Confidence = Literal["high", "medium", "low", "unknown"]


class SpecField(BaseModel):
    value: str = "unknown"
    source: str = ""
    confidence: Confidence = "unknown"
    needs_review: bool = True


class EvidenceItem(BaseModel):
    point: str
    evidence: str
    source: str
    confidence: Literal["high", "medium", "low"] = "low"


class Conflict(BaseModel):
    field: str
    values: list[str]
    sources: list[str] = Field(default_factory=list)


class ResearchOutput(BaseModel):
    product_name: str
    product_category: str
    target_audience: str
    region: str
    last_updated: str
    specs: dict[str, SpecField]
    selling_points: list[EvidenceItem] = Field(default_factory=list)
    weaknesses: list[EvidenceItem] = Field(default_factory=list)
    competitors: list[str] = Field(default_factory=list)
    conflicts: list[Conflict] = Field(default_factory=list)
    unknown_fields: list[str] = Field(default_factory=list)
    source_urls: list[str] = Field(default_factory=list)
