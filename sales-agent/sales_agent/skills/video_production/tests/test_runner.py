from sales_agent.skills.deck_generation.runner import run_deck_generation
from sales_agent.skills.product_research.runner import run_product_research
from sales_agent.skills.sales_copywriting.runner import run_sales_copywriting
from sales_agent.skills.video_production.runner import run_video_production


def _prepared_context(workflow_context):
    run_product_research(workflow_context)
    run_sales_copywriting(workflow_context)
    run_deck_generation(workflow_context)
    return workflow_context


def test_voiceover_txt_can_be_generated(workflow_context):
    context = _prepared_context(workflow_context)

    run_video_production(context)

    assert context.artifacts["voiceover_txt"].exists()
    assert context.artifacts["voiceover_txt"].read_text(encoding="utf-8").strip()


def test_subtitles_srt_can_be_generated(workflow_context):
    context = _prepared_context(workflow_context)

    run_video_production(context)

    content = context.artifacts["subtitles_srt"].read_text(encoding="utf-8")
    assert "00:00:00,000 -->" in content
    assert "\n1\n" not in content[:1]


def test_video_mp4_generation_flow_runs_with_mock_assets(workflow_context):
    context = _prepared_context(workflow_context)

    run_video_production(context)

    assert context.artifacts["video_mp4"].exists()
    assert context.artifacts["video_mp4"].stat().st_size > 0


def test_missing_real_tts_does_not_crash(workflow_context):
    context = _prepared_context(workflow_context)

    run_video_production(context)

    assert context.artifacts["narration_wav"].exists()
    log = context.artifacts["video_log"].read_text(encoding="utf-8")
    assert "MockTTSProvider" in log


def test_missing_ppt_export_tool_uses_fallback_images(workflow_context):
    context = _prepared_context(workflow_context)

    run_video_production(context)

    slide_images = context.artifacts["video_mp4"].parent / "slide_images"
    assert slide_images.exists()
    assert list(slide_images.glob("slide_*.png"))
    log = context.artifacts["video_log"].read_text(encoding="utf-8")
    assert "DeckPlanImageExporter" in log
