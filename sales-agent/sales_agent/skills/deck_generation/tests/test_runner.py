import json

from pptx import Presentation

from sales_agent.schemas.config import DeckConfig, ProductConfig
from sales_agent.skills.deck_generation.runner import run_deck_generation
from sales_agent.skills.product_research.runner import run_product_research
from sales_agent.skills.sales_copywriting.runner import run_sales_copywriting
from sales_agent.workflows.context import WorkflowContext


def _context(tmp_path, config: ProductConfig) -> WorkflowContext:
    return WorkflowContext(config=config, config_path=tmp_path / "config.yaml", run_dir=tmp_path / "run")


def _prepared_context(tmp_path, slide_count: int = 9) -> WorkflowContext:
    config = ProductConfig(
        product_name="Deck Phone",
        product_category="smartphone",
        target_audience="commuters",
        reference_texts=[
            "Price: 1999 RMB. Chipset: Snapdragon 8 Gen 2. Screen: 6.7 inch OLED 120Hz. "
            "Camera: 50MP main camera. Battery: 5000mAh. Charging: 80W fast charging. "
            "Weight: 195g. Storage: 256GB. Selling point: suitable for gaming. Weakness: not for tiny hands."
        ],
        competitor_names=["Competitor A"],
        deck=DeckConfig(slide_count=slide_count, aspect_ratio="16:9", theme="clean_tech"),
    )
    context = _context(tmp_path, config)
    run_product_research(context)
    run_sales_copywriting(context)
    return context


def test_deck_generation_creates_deck_plan_json(tmp_path):
    context = _prepared_context(tmp_path)

    run_deck_generation(context)

    assert context.artifacts["deck_plan_json"].exists()


def test_deck_generation_creates_pptx(tmp_path):
    context = _prepared_context(tmp_path)

    run_deck_generation(context)

    assert context.artifacts["deck_pptx"].exists()
    assert context.artifacts["deck_pptx"].stat().st_size > 0


def test_deck_plan_slide_count_is_correct(tmp_path):
    context = _prepared_context(tmp_path, slide_count=8)

    run_deck_generation(context)

    data = json.loads(context.artifacts["deck_plan_json"].read_text(encoding="utf-8"))
    assert data["slide_count"] == 8
    assert len(data["slides"]) == 8


def test_every_slide_has_title_and_speaker_notes(tmp_path):
    context = _prepared_context(tmp_path)

    run_deck_generation(context)

    data = json.loads(context.artifacts["deck_plan_json"].read_text(encoding="utf-8"))
    assert all(slide["title"] for slide in data["slides"])
    assert all(slide["speaker_notes"] for slide in data["slides"])


def test_comparison_slide_contains_table(tmp_path):
    context = _prepared_context(tmp_path)

    run_deck_generation(context)

    prs = Presentation(str(context.artifacts["deck_pptx"]))
    comparison_slide = prs.slides[5]
    assert any(shape.has_table for shape in comparison_slide.shapes)
