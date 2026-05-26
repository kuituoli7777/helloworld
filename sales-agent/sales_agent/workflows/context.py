from pathlib import Path

from pydantic import BaseModel, Field

from sales_agent.schemas.config import ProductConfig


class WorkflowContext(BaseModel):
    config: ProductConfig
    config_path: Path
    run_dir: Path
    artifacts: dict[str, Path] = Field(default_factory=dict)

    def stage_dir(self, name: str) -> Path:
        path = self.run_dir / name
        path.mkdir(parents=True, exist_ok=True)
        return path

    def add_artifact(self, name: str, path: Path) -> None:
        self.artifacts[name] = path
