from pathlib import Path

import typer

from sales_agent.schemas.config import ProductConfig
from sales_agent.schemas.research import ResearchOutput
from sales_agent.skills.deck_generation.runner import (
    load_config_from_research,
    run_deck_generation_for_product,
)
from sales_agent.skills.product_research.runner import run_product_research
from sales_agent.skills.sales_copywriting.runner import run_sales_copywriting_for_product
from sales_agent.skills.video_production.runner import run_video_production_for_product
from sales_agent.utils.files import read_yaml
from sales_agent.utils.paths import slugify
from sales_agent.web.server import run_web_server
from sales_agent.workflows.context import WorkflowContext
from sales_agent.workflows.runner import StageName, run_workflow

app = typer.Typer(help="AI Agent video sales workflow CLI.")


@app.callback()
def main() -> None:
    """AI Agent video sales workflow CLI."""


@app.command("run")
def run(
    config: Path = typer.Option(
        ...,
        "--config",
        "-c",
        exists=True,
        file_okay=True,
        dir_okay=False,
        readable=True,
        help="Path to a product YAML config.",
    ),
    start_from: StageName = typer.Option(
        "research",
        "--start-from",
        help="Stage to start from: research, write, deck, video, quality.",
    ),
    skip_video: bool = typer.Option(False, "--skip-video", help="Skip video generation and run quality review without video outputs."),
    force: bool = typer.Option(False, "--force", help="Overwrite existing product outputs before running from research."),
) -> None:
    """Run the full workflow with managed outputs and manifest."""
    context = run_workflow(config, start_from=start_from, skip_video=skip_video, force=force, logger=typer.echo)
    typer.echo(f"Run completed: {context.run_dir}")


@app.command("research")
def research(
    config: Path = typer.Option(
        ...,
        "--config",
        "-c",
        exists=True,
        file_okay=True,
        dir_okay=False,
        readable=True,
        help="Path to a product YAML config.",
    )
) -> None:
    """Run only Product Research and write outputs/{product_slug}/ artifacts."""
    product_config = ProductConfig.model_validate(read_yaml(config))
    output_dir = Path("outputs") / slugify(product_config.product_name)
    context = WorkflowContext(config=product_config, config_path=config, run_dir=output_dir)
    run_product_research(context, output_dir=output_dir)
    typer.echo(f"Research completed: {output_dir}")


@app.command("write")
def write(
    product: Path = typer.Option(
        ...,
        "--product",
        "-p",
        exists=True,
        file_okay=False,
        dir_okay=True,
        readable=True,
        writable=True,
        help="Product output directory containing research.json and comparison.csv.",
    ),
    config: Path | None = typer.Option(
        None,
        "--config",
        "-c",
        exists=True,
        file_okay=True,
        dir_okay=False,
        readable=True,
        help="Optional YAML config with writing settings.",
    ),
) -> None:
    """Run only Sales Copywriting for an existing product output directory."""
    product_config = _load_product_config_for_write(product, config)
    run_sales_copywriting_for_product(product, product_config)
    typer.echo(f"Copywriting completed: {product}")


@app.command("deck")
def deck(
    product: Path = typer.Option(
        ...,
        "--product",
        "-p",
        exists=True,
        file_okay=False,
        dir_okay=True,
        readable=True,
        writable=True,
        help="Product output directory containing research.json, article.md, video_script.md, and comparison.csv.",
    ),
    config: Path | None = typer.Option(
        None,
        "--config",
        "-c",
        exists=True,
        file_okay=True,
        dir_okay=False,
        readable=True,
        help="Optional YAML config with deck settings.",
    ),
) -> None:
    """Generate deck_plan.json and editable deck.pptx for a product directory."""
    product_config = ProductConfig.model_validate(read_yaml(config)) if config else load_config_from_research(product)
    run_deck_generation_for_product(product, product_config)
    typer.echo(f"Deck completed: {product}")


@app.command("video")
def video(
    product: Path = typer.Option(
        ...,
        "--product",
        "-p",
        exists=True,
        file_okay=False,
        dir_okay=True,
        readable=True,
        writable=True,
        help="Product output directory containing deck.pptx, deck_plan.json, and video_script.md.",
    ),
    config: Path | None = typer.Option(
        None,
        "--config",
        "-c",
        exists=True,
        file_okay=True,
        dir_okay=False,
        readable=True,
        help="Optional YAML config with video settings.",
    ),
) -> None:
    """Generate voiceover.txt, subtitles.srt, and video.mp4 for a product directory."""
    product_config = ProductConfig.model_validate(read_yaml(config)) if config else load_config_from_research(product)
    run_video_production_for_product(product, product_config)
    typer.echo(f"Video completed: {product}")


@app.command("web")
def web(
    host: str = typer.Option("127.0.0.1", "--host", help="Host for the review web server."),
    port: int = typer.Option(8000, "--port", help="Port for the review web server."),
    outputs: Path = typer.Option(Path("outputs"), "--outputs", help="Outputs directory to review."),
) -> None:
    """Start the minimal web review UI."""
    run_web_server(host=host, port=port, outputs_root=outputs)


def _load_product_config_for_write(product_dir: Path, config_path: Path | None) -> ProductConfig:
    if config_path:
        return ProductConfig.model_validate(read_yaml(config_path))

    research_path = product_dir / "research.json"
    if not research_path.exists():
        raise typer.BadParameter(f"Missing research.json in {product_dir}")
    import json

    research = ResearchOutput.model_validate(json.loads(research_path.read_text(encoding="utf-8")))
    return ProductConfig(
        product_name=research.product_name,
        product_category=research.product_category,
        target_audience=research.target_audience,
        region=research.region,
        competitor_names=research.competitors,
    )


if __name__ == "__main__":
    app()
