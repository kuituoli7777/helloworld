from pathlib import Path

import pytest

from sales_agent.schemas.config import ProductConfig
from sales_agent.workflows.context import WorkflowContext


@pytest.fixture
def sample_config() -> ProductConfig:
    return ProductConfig(
        product_name="测试产品",
        product_category="consumer_electronics",
        target_audience="测试用户",
        reference_texts=["Price: 999 RMB. Battery: 5000mAh. Charging: 33W fast charging."],
        competitor_names=["竞品 A"],
    )


@pytest.fixture
def workflow_context(tmp_path: Path, sample_config: ProductConfig) -> WorkflowContext:
    return WorkflowContext(config=sample_config, config_path=tmp_path / "config.yaml", run_dir=tmp_path / "run")
