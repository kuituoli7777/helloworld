from __future__ import annotations

import shutil
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Literal

from sales_agent.review.quality_reviewer import run_quality_review
from sales_agent.schemas.config import ProductConfig
from sales_agent.skills.deck_generation.runner import run_deck_generation
from sales_agent.skills.product_research.runner import run_product_research
from sales_agent.skills.sales_copywriting.runner import run_sales_copywriting
from sales_agent.skills.video_production.runner import run_video_production
from sales_agent.utils.files import read_yaml, write_json
from sales_agent.utils.paths import slugify
from sales_agent.workflows.context import WorkflowContext


StageName = Literal["research", "write", "deck", "video", "quality"]
STAGES: list[StageName] = ["research", "write", "deck", "video", "quality"]

ARTIFACT_FILES = {
    "research_json": "research.json",
    "comparison_csv": "comparison.csv",
    "source_report_md": "source_report.md",
    "article_md": "article.md",
    "video_script_md": "video_script.md",
    "compliance_notes_md": "compliance_notes.md",
    "deck_plan_json": "deck_plan.json",
    "deck_pptx": "deck.pptx",
    "voiceover_txt": "voiceover.txt",
    "narration_wav": "narration.wav",
    "subtitles_srt": "subtitles.srt",
    "video_mp4": "video.mp4",
    "quality_report_json": "quality_report.json",
    "quality_report_md": "quality_report.md",
}

STAGE_OUTPUTS: dict[StageName, list[str]] = {
    "research": ["research_json", "comparison_csv", "source_report_md"],
    "write": ["article_md", "video_script_md", "compliance_notes_md"],
    "deck": ["deck_plan_json", "deck_pptx"],
    "video": ["voiceover_txt", "narration_wav", "subtitles_srt", "video_mp4"],
    "quality": ["quality_report_json", "quality_report_md"],
}


@dataclass
class StageRecord:
    status: str = "pending"
    started_at: str | None = None
    ended_at: str | None = None
    error: str | None = None
    outputs: dict[str, str] = field(default_factory=dict)


def run_workflow(
    config_path: Path,
    start_from: StageName = "research",
    skip_video: bool = False,
    force: bool = False,
    logger: Callable[[str], None] | None = None,
) -> WorkflowContext:
    log = logger or print
    config = ProductConfig.model_validate(read_yaml(config_path))
    run_dir = Path("outputs") / slugify(config.product_name)
    run_dir.mkdir(parents=True, exist_ok=True)
    context = WorkflowContext(config=config, config_path=config_path, run_dir=run_dir)
    _hydrate_existing_artifacts(context)

    if force and start_from == "research":
        _clear_outputs(run_dir)
        context.artifacts.clear()
        run_dir.mkdir(parents=True, exist_ok=True)

    selected_stages = _selected_stages(start_from, skip_video)
    manifest = _new_manifest(config, config_path, run_dir, selected_stages, start_from, skip_video, force)
    manifest_path = run_dir / "manifest.json"
    write_json(manifest_path, manifest)

    log(f"[run] product={config.product_name}")
    log(f"[run] output_dir={run_dir}")
    log(f"[run] stages={', '.join(selected_stages)}")

    for stage in selected_stages:
        record = manifest["stages"][stage]
        record["status"] = "running"
        record["started_at"] = _now()
        write_json(manifest_path, manifest)
        log(f"[{stage}] start")
        try:
            _run_stage(stage, context, run_dir, skip_video)
            _register_stage_outputs(context, run_dir, stage, skip_video)
            record["status"] = "success"
            record["outputs"] = {name: str(context.artifacts[name]) for name in STAGE_OUTPUTS[stage] if name in context.artifacts}
            log(f"[{stage}] success")
        except Exception as exc:
            record["status"] = "failed"
            record["error"] = str(exc)
            record["ended_at"] = _now()
            manifest["ended_at"] = _now()
            manifest["status"] = "failed"
            write_json(manifest_path, manifest)
            log(f"[{stage}] failed: {exc}")
            raise RuntimeError(f"Stage '{stage}' failed: {exc}") from exc
        record["ended_at"] = _now()
        write_json(manifest_path, manifest)

    manifest["status"] = "success"
    manifest["ended_at"] = _now()
    manifest["artifacts"] = {name: str(path) for name, path in context.artifacts.items()}
    write_json(manifest_path, manifest)
    context.add_artifact("manifest_json", manifest_path)
    log("[run] complete")
    return context


def _run_stage(stage: StageName, context: WorkflowContext, run_dir: Path, skip_video: bool) -> None:
    if stage == "research":
        run_product_research(context, output_dir=run_dir)
    elif stage == "write":
        run_sales_copywriting(context, product_dir=run_dir)
    elif stage == "deck":
        run_deck_generation(context, product_dir=run_dir)
    elif stage == "video":
        run_video_production(context, product_dir=run_dir)
    elif stage == "quality":
        run_quality_review(context, product_dir=run_dir, skip_video=skip_video)
    else:
        raise ValueError(f"Unknown stage: {stage}")


def _selected_stages(start_from: StageName, skip_video: bool) -> list[StageName]:
    if start_from not in STAGES:
        raise ValueError(f"Invalid start stage: {start_from}")
    stages = STAGES[STAGES.index(start_from) :]
    if skip_video:
        stages = [stage for stage in stages if stage != "video"]
    return stages


def _hydrate_existing_artifacts(context: WorkflowContext) -> None:
    for name, filename in ARTIFACT_FILES.items():
        path = context.run_dir / filename
        if path.exists():
            context.add_artifact(name, path)


def _register_stage_outputs(context: WorkflowContext, run_dir: Path, stage: StageName, skip_video: bool) -> None:
    for name in STAGE_OUTPUTS[stage]:
        path = run_dir / ARTIFACT_FILES[name]
        if path.exists():
            context.add_artifact(name, path)
    if stage == "quality" and skip_video:
        return


def _clear_outputs(run_dir: Path) -> None:
    if not run_dir.exists():
        return
    for child in run_dir.iterdir():
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()


def _new_manifest(
    config: ProductConfig,
    config_path: Path,
    run_dir: Path,
    selected_stages: list[StageName],
    start_from: StageName,
    skip_video: bool,
    force: bool,
) -> dict:
    return {
        "status": "running",
        "product_name": config.product_name,
        "config_path": str(config_path),
        "output_dir": str(run_dir),
        "started_at": _now(),
        "ended_at": None,
        "options": {
            "start_from": start_from,
            "skip_video": skip_video,
            "force": force,
        },
        "config": config.model_dump(),
        "stages": {stage: StageRecord().__dict__ for stage in selected_stages},
        "artifacts": {},
    }


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()
