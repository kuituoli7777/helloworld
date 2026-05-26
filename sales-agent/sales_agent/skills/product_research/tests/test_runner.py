import csv
import json

from sales_agent.schemas.config import ProductConfig
from sales_agent.llm_providers.base import LLMProviderError
from sales_agent.llm_providers.base import BaseLLMProvider
from sales_agent.skills.product_research.extractor import LLMResearchExtractor
from sales_agent.skills.product_research.runner import run_product_research
from sales_agent.workflows.context import WorkflowContext


def _context(tmp_path, config: ProductConfig) -> WorkflowContext:
    return WorkflowContext(config=config, config_path=tmp_path / "config.yaml", run_dir=tmp_path / "run")


def test_product_research_runner_creates_research_json(tmp_path):
    config = ProductConfig(
        product_name="Test Phone",
        product_category="smartphone",
        target_audience="students",
        reference_texts=[
            "Price: 1999 RMB. Chipset: Snapdragon 8 Gen 2. Screen: 6.7 inch OLED 120Hz. "
            "Camera: 50MP main camera. Battery: 5000mAh. Charging: 80W fast charging. "
            "Weight: 195g. Storage: 256GB. Selling point: suitable for gaming."
        ],
    )
    context = _context(tmp_path, config)

    run_product_research(context)

    data = json.loads(context.artifacts["research_json"].read_text(encoding="utf-8"))
    assert data["product_name"] == "Test Phone"
    assert data["specs"]["chipset"]["value"] != "unknown"
    assert data["specs"]["battery"]["value"] != "unknown"


def test_product_research_marks_unknown_when_sources_missing(tmp_path):
    config = ProductConfig(product_name="No Source", product_category="unknown", target_audience="buyers")
    context = _context(tmp_path, config)

    run_product_research(context)

    data = json.loads(context.artifacts["research_json"].read_text(encoding="utf-8"))
    assert data["specs"]["price_range"]["value"] == "unknown"
    assert data["specs"]["price_range"]["confidence"] == "unknown"
    assert "price_range" in data["unknown_fields"]


def test_product_research_records_conflicts(tmp_path):
    config = ProductConfig(
        product_name="Conflict Phone",
        product_category="smartphone",
        target_audience="buyers",
        reference_texts=[
            "Battery: 5000mAh. Charging: 80W fast charging.",
            "Battery: 4500mAh. Charging: 66W fast charging.",
        ],
    )
    context = _context(tmp_path, config)

    run_product_research(context)

    data = json.loads(context.artifacts["research_json"].read_text(encoding="utf-8"))
    fields = {item["field"] for item in data["conflicts"]}
    assert "battery" in fields
    assert "charging" in fields
    assert data["specs"]["battery"]["value"] == "conflict"


def test_product_research_generates_comparison_csv(tmp_path):
    config = ProductConfig(
        product_name="CSV Phone",
        product_category="smartphone",
        target_audience="buyers",
        reference_texts=["Price: 2999 RMB. Chipset: Dimensity 9300. Battery: 5000mAh."],
    )
    context = _context(tmp_path, config)

    run_product_research(context)

    with context.artifacts["comparison_csv"].open("r", encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))

    assert rows[0]["product_name"] == "CSV Phone"
    assert "price_range" in rows[0]
    assert "needs_review" in rows[0]


class BadJSONProvider(BaseLLMProvider):
    def generate_text(self, prompt, context):
        return "bad"

    def generate_json(self, prompt, context, schema=None):
        raise LLMProviderError("provider returned non-json")


def test_product_research_falls_back_when_llm_fails(tmp_path):
    config = ProductConfig(
        product_name="Fallback Phone",
        product_category="smartphone",
        target_audience="buyers",
        reference_texts=["Battery: 5000mAh. Charging: 80W fast charging."],
    )
    context = _context(tmp_path, config)

    run_product_research(context, extractor=LLMResearchExtractor(BadJSONProvider()))

    data = json.loads(context.artifacts["research_json"].read_text(encoding="utf-8"))
    assert data["specs"]["battery"]["value"] != "unknown"
