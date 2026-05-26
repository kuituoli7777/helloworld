import json

from sales_agent.llm_providers.base import BaseLLMProvider, LLMProviderError
from sales_agent.schemas.config import ProductConfig
from sales_agent.skills.product_research.runner import run_product_research
from sales_agent.skills.sales_copywriting.compliance import sanitize_text
from sales_agent.skills.sales_copywriting.runner import run_sales_copywriting
from sales_agent.skills.sales_copywriting.writer import CopywritingInput, LLMCopywriter
from sales_agent.workflows.context import WorkflowContext


def _context(tmp_path, config: ProductConfig) -> WorkflowContext:
    return WorkflowContext(config=config, config_path=tmp_path / "config.yaml", run_dir=tmp_path / "run")


def test_sales_copywriting_reads_research_json(tmp_path):
    config = ProductConfig(
        product_name="Copy Phone",
        product_category="smartphone",
        target_audience="students",
        reference_texts=["Price: 1999 RMB. Battery: 5000mAh. Selling point: suitable for gaming."],
    )
    context = _context(tmp_path, config)
    run_product_research(context)

    run_sales_copywriting(context)

    article = context.artifacts["article_md"].read_text(encoding="utf-8")
    assert "Copy Phone" in article
    assert "5000mAh" in article


def test_sales_copywriting_generates_article_and_video_script(tmp_path):
    config = ProductConfig(
        product_name="Script Phone",
        product_category="smartphone",
        target_audience="commuters",
        reference_texts=["Chipset: Snapdragon 8 Gen 2. Charging: 80W fast charging."],
    )
    context = _context(tmp_path, config)
    run_product_research(context)

    run_sales_copywriting(context)

    assert context.artifacts["article_md"].exists()
    assert context.artifacts["video_script_md"].exists()
    script = context.artifacts["video_script_md"].read_text(encoding="utf-8")
    assert "# 视频口播稿" in script
    assert "- section:" in script


def test_sales_copywriting_records_risky_terms():
    sanitized, result = sanitize_text("这是最强产品，全网最低，百分百适合。")

    assert "最强" not in sanitized
    assert "全网最低" not in sanitized
    assert "最强" in result.risk_terms_found


def test_unknown_specs_are_not_written_as_confirmed_claims(tmp_path):
    config = ProductConfig(product_name="Unknown Phone", product_category="smartphone", target_audience="buyers")
    context = _context(tmp_path, config)
    run_product_research(context)

    run_sales_copywriting(context)

    article = context.artifacts["article_md"].read_text(encoding="utf-8")
    data = json.loads(context.artifacts["research_json"].read_text(encoding="utf-8"))
    assert data["specs"]["price_range"]["value"] == "unknown"
    assert "price_range 暂未在来源中确认" in article
    assert "price_range 来源显示为 unknown" not in article


class BadJSONProvider(BaseLLMProvider):
    def generate_text(self, prompt, context):
        return "bad"

    def generate_json(self, prompt, context, schema=None):
        raise LLMProviderError("provider returned non-json")


def test_sales_copywriting_falls_back_when_llm_returns_non_json(tmp_path):
    config = ProductConfig(
        product_name="Fallback Copy",
        product_category="smartphone",
        target_audience="buyers",
        reference_texts=["Battery: 5000mAh. Selling point: suitable for daily use."],
    )
    context = _context(tmp_path, config)
    run_product_research(context)
    research = json.loads(context.artifacts["research_json"].read_text(encoding="utf-8"))

    from sales_agent.schemas.research import ResearchOutput

    result = LLMCopywriter(BadJSONProvider()).write(
        CopywritingInput(
            config=config,
            research=ResearchOutput.model_validate(research),
            comparison_rows=[],
        )
    )

    assert "# Fallback Copy选购建议" in result.article
