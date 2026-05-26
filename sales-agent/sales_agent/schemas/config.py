from typing import Literal

from pydantic import BaseModel, Field, model_validator


class WritingConfig(BaseModel):
    style: Literal["rational_review", "hard_sell", "lifestyle_seeding", "comparison_decision"] = "comparison_decision"
    platform: str = "short_video"
    duration_seconds: int = 90
    cta_strength: Literal["low", "medium", "high"] = "medium"


class DeckConfig(BaseModel):
    theme: str = "clean_tech"
    aspect_ratio: Literal["16:9", "9:16"] = "9:16"
    slide_count: int = 9


class VideoConfig(BaseModel):
    voice_style: str = "natural_female"
    duration_seconds: int = 90
    fps: int = 24
    narration_path: str | None = None
    background_music: str | None = None
    aspect_ratio: Literal["16:9", "9:16"] | None = None
    resolution: dict[str, int] = Field(default_factory=dict)
    subtitles: dict = Field(default_factory=dict)


class LLMConfig(BaseModel):
    provider: Literal["mock", "http"] = "mock"
    model: str = "mock"
    endpoint: str | None = None
    api_key_env: str = "SALES_AGENT_LLM_API_KEY"
    timeout_seconds: int = 30


class QualityConfig(BaseModel):
    fail_on_missing_core_files: bool = True
    require_human_review: bool = False


class ProductConfig(BaseModel):
    product_name: str
    product_category: str
    target_audience: str
    region: str = "CN"
    reference_urls: list[str] = Field(default_factory=list)
    reference_texts: list[str] = Field(default_factory=list)
    competitor_names: list[str] = Field(default_factory=list)
    writing: WritingConfig = Field(default_factory=WritingConfig)
    deck: DeckConfig = Field(default_factory=DeckConfig)
    video: VideoConfig = Field(default_factory=VideoConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    quality: QualityConfig = Field(default_factory=QualityConfig)
    style: str = "comparison"
    platform: str = "short_video"
    duration_seconds: int = 90
    cta_strength: Literal["low", "medium", "high"] = "medium"
    aspect_ratio: Literal["16:9", "9:16"] = "9:16"
    slide_count: int = 8
    theme: str = "clean_tech"
    voice_style: str = "natural_female"

    @model_validator(mode="before")
    @classmethod
    def support_nested_config(cls, data):
        if not isinstance(data, dict):
            return data
        normalized = dict(data)

        product = normalized.get("product")
        if isinstance(product, dict):
            mapping = {
                "name": "product_name",
                "category": "product_category",
                "target_audience": "target_audience",
                "region": "region",
                "reference_urls": "reference_urls",
                "competitor_names": "competitor_names",
            }
            for source_key, target_key in mapping.items():
                if source_key in product and target_key not in normalized:
                    normalized[target_key] = product[source_key]

        video = normalized.get("video")
        if isinstance(video, dict):
            video = dict(video)
            voice = video.get("voice")
            if isinstance(voice, dict) and "style" in voice and "voice_style" not in video:
                video["voice_style"] = voice["style"]
            if "duration_seconds" not in video and isinstance(normalized.get("writing"), dict):
                duration = normalized["writing"].get("duration_seconds")
                if duration:
                    video["duration_seconds"] = duration
            background_music = video.get("background_music")
            if isinstance(background_music, dict):
                video["background_music"] = None if not background_music.get("enabled") else background_music.get("path")
            normalized["video"] = video

        return normalized
