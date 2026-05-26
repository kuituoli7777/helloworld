from typing import Literal

from pydantic import BaseModel, Field


CheckStatus = Literal["pass", "warning", "fail"]


class QualityIssue(BaseModel):
    message: str
    recommendation: str
    file: str | None = None


class QualitySection(BaseModel):
    status: CheckStatus
    issues: list[QualityIssue] = Field(default_factory=list)


class QualityReport(BaseModel):
    overall_status: CheckStatus
    checks: dict[str, QualitySection]
    missing_files: list[str] = Field(default_factory=list)
    needs_human_review: bool = True
    recommendations: list[str] = Field(default_factory=list)
