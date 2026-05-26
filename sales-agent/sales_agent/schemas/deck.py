from typing import Literal

from pydantic import BaseModel, Field


LayoutType = Literal[
    "cover",
    "pain_point",
    "specs",
    "selling_point",
    "comparison",
    "audience",
    "buying_advice",
    "cta",
]


class SlidePlan(BaseModel):
    slide_index: int
    layout_type: LayoutType
    title: str
    main_message: str
    bullets: list[str] = Field(default_factory=list)
    speaker_notes: str
    visual_suggestion: str = ""
    data_sources: list[str] = Field(default_factory=list)


class DeckPlan(BaseModel):
    product_name: str
    theme: str
    aspect_ratio: Literal["16:9", "9:16"]
    slide_count: int
    slides: list[SlidePlan]
