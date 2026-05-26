from __future__ import annotations

import csv
import json
from pathlib import Path

from sales_agent.llm_providers.factory import create_llm_provider
from sales_agent.schemas.config import ProductConfig
from sales_agent.schemas.research import ResearchOutput
from sales_agent.skills.sales_copywriting.writer import CopywritingInput, LLMCopywriter
from sales_agent.utils.files import write_text
from sales_agent.workflows.context import WorkflowContext


def run_sales_copywriting(context: WorkflowContext, product_dir: Path | None = None) -> None:
    output_dir = product_dir or context.stage_dir("02_copywriting")
    output_dir.mkdir(parents=True, exist_ok=True)

    research_path = _resolve_input_path(context, product_dir, "research_json", "research.json")
    comparison_path = _resolve_input_path(context, product_dir, "comparison_csv", "comparison.csv")
    research = ResearchOutput.model_validate(json.loads(research_path.read_text(encoding="utf-8")))
    comparison_rows = _read_comparison(comparison_path)

    writer = LLMCopywriter(create_llm_provider(context.config.llm))
    result = writer.write(
        CopywritingInput(
            config=context.config,
            research=research,
            comparison_rows=comparison_rows,
        )
    )

    article_path = output_dir / "article.md"
    script_path = output_dir / "video_script.md"
    notes_path = output_dir / "compliance_notes.md"
    write_text(article_path, result.article)
    write_text(script_path, result.video_script)
    write_text(notes_path, result.compliance_notes)

    context.add_artifact("article_md", article_path)
    context.add_artifact("video_script_md", script_path)
    context.add_artifact("compliance_notes_md", notes_path)


def run_sales_copywriting_for_product(product_dir: Path, config: ProductConfig) -> WorkflowContext:
    context = WorkflowContext(config=config, config_path=product_dir / "config.yaml", run_dir=product_dir)
    run_sales_copywriting(context, product_dir=product_dir)
    return context


def _resolve_input_path(context: WorkflowContext, product_dir: Path | None, artifact_name: str, filename: str) -> Path:
    if product_dir:
        path = product_dir / filename
    else:
        path = context.artifacts.get(artifact_name) or context.run_dir / "01_research" / filename
    if not path.exists():
        raise FileNotFoundError(f"Missing required copywriting input: {path}")
    return path


def _read_comparison(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))
