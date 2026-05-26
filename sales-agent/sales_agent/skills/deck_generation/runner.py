from __future__ import annotations

import json
from pathlib import Path

from sales_agent.schemas.config import ProductConfig
from sales_agent.schemas.research import ResearchOutput
from sales_agent.skills.deck_generation.planner import DeckPlanner, load_deck_inputs, load_deck_inputs_from_paths
from sales_agent.skills.deck_generation.pptx_builder import build_pptx
from sales_agent.utils.files import write_json
from sales_agent.workflows.context import WorkflowContext


def run_deck_generation(context: WorkflowContext, product_dir: Path | None = None) -> None:
    output_dir = product_dir or context.stage_dir("03_deck")
    output_dir.mkdir(parents=True, exist_ok=True)

    inputs = load_deck_inputs(product_dir, context.config) if product_dir else _load_stage_inputs(context)
    deck_plan = DeckPlanner().plan(inputs)

    deck_plan_path = output_dir / "deck_plan.json"
    deck_path = output_dir / "deck.pptx"
    write_json(deck_plan_path, deck_plan.model_dump())
    build_pptx(deck_path, deck_plan, inputs.comparison_rows)

    context.add_artifact("deck_plan_json", deck_plan_path)
    context.add_artifact("deck_pptx", deck_path)


def run_deck_generation_for_product(product_dir: Path, config: ProductConfig) -> WorkflowContext:
    context = WorkflowContext(config=config, config_path=product_dir / "config.yaml", run_dir=product_dir)
    run_deck_generation(context, product_dir=product_dir)
    return context


def load_config_from_research(product_dir: Path) -> ProductConfig:
    research_path = product_dir / "research.json"
    if not research_path.exists():
        raise FileNotFoundError(f"Missing research.json in {product_dir}")
    research = ResearchOutput.model_validate(json.loads(research_path.read_text(encoding="utf-8")))
    return ProductConfig(
        product_name=research.product_name,
        product_category=research.product_category,
        target_audience=research.target_audience,
        region=research.region,
        competitor_names=research.competitors,
    )


def _load_stage_inputs(context: WorkflowContext):
    required = ["research_json", "comparison_csv", "article_md", "video_script_md"]
    if all(name in context.artifacts for name in required):
        return load_deck_inputs_from_paths(
            config=context.config,
            research_path=context.artifacts["research_json"],
            comparison_path=context.artifacts["comparison_csv"],
            article_path=context.artifacts["article_md"],
            video_script_path=context.artifacts["video_script_md"],
        )
    return load_deck_inputs(context.run_dir, context.config)
