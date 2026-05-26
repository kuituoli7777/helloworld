from sales_agent.schemas.config import ProductConfig


def test_nested_product_config_is_supported():
    config = ProductConfig.model_validate(
        {
            "product": {
                "name": "小米17 Max",
                "category": "smartphone",
                "region": "CN",
                "target_audience": "喜欢大屏，喜欢拍照的用户",
                "reference_urls": [],
                "competitor_names": ["竞品 A", "竞品 B"],
            },
            "writing": {"style": "rational_review", "duration_seconds": 180},
            "deck": {"aspect_ratio": "9:16", "slide_count": 9},
            "video": {
                "fps": 30,
                "voice": {"provider": "mock", "style": "natural"},
                "background_music": {"enabled": False},
            },
            "llm": {"provider": "mock", "model": "mock"},
        }
    )

    assert config.product_name == "小米17 Max"
    assert config.product_category == "smartphone"
    assert config.video.voice_style == "natural"
    assert config.video.background_music is None
    assert config.quality.require_human_review is False


def test_quality_config_is_supported():
    config = ProductConfig.model_validate(
        {
            "product": {"name": "Demo", "category": "demo", "target_audience": "buyers"},
            "quality": {"fail_on_missing_core_files": True, "require_human_review": True},
        }
    )

    assert config.quality.require_human_review is True
