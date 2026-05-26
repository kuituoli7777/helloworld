from __future__ import annotations

import json
import math
from pathlib import Path

from sales_agent.schemas.config import ProductConfig
from sales_agent.schemas.deck import DeckPlan
from sales_agent.skills.video_production.composer import FFmpegVideoComposer, VideoComposer
from sales_agent.skills.video_production.exporter import DeckPlanImageExporter, SlideExporter
from sales_agent.skills.video_production.subtitles import build_subtitles
from sales_agent.skills.video_production.tts import MockTTSProvider, ProvidedAudioTTSProvider, TTSProvider
from sales_agent.utils.files import write_text
from sales_agent.workflows.context import WorkflowContext


def run_video_production(
    context: WorkflowContext,
    product_dir: Path | None = None,
    tts_provider: TTSProvider | None = None,
    slide_exporter: SlideExporter | None = None,
    video_composer: VideoComposer | None = None,
) -> None:
    output_dir = product_dir or context.stage_dir("04_video")
    output_dir.mkdir(parents=True, exist_ok=True)
    deck_plan_path = _resolve_input_path(context, product_dir, "deck_plan_json", "deck_plan.json")
    deck_pptx_path = _resolve_input_path(context, product_dir, "deck_pptx", "deck.pptx")
    video_script_path = _resolve_input_path(context, product_dir, "video_script_md", "video_script.md")
    deck_plan = DeckPlan.model_validate(json.loads(deck_plan_path.read_text(encoding="utf-8")))

    log: list[str] = []
    notes = [slide.speaker_notes for slide in deck_plan.slides]
    durations = estimate_page_durations(notes, target_seconds=context.config.video.duration_seconds)
    voiceover_text = "\n\n".join(notes)

    voiceover_path = output_dir / "voiceover.txt"
    narration_path = output_dir / "narration.wav"
    subtitles_path = output_dir / "subtitles.srt"
    video_path = output_dir / "video.mp4"
    slide_images_dir = output_dir / "slide_images"
    log_path = output_dir / "video_production.log"

    write_text(voiceover_path, voiceover_text)
    log.append(f"Voiceover path: {voiceover_path}")
    log.append(f"Video script input: {video_script_path}")

    tts = tts_provider or _default_tts_provider(context.config)
    tts.synthesize(voiceover_text, narration_path, sum(durations), context.config.video.voice_style)
    log.append(f"Audio path: {narration_path}")
    log.append(f"Audio mode: {tts.__class__.__name__}")

    srt, cues = build_subtitles(notes, durations)
    write_text(subtitles_path, srt)
    log.append(f"Subtitle cues: {len(cues)}")

    exporter = slide_exporter or DeckPlanImageExporter()
    image_paths = exporter.export(deck_pptx_path, deck_plan, slide_images_dir)
    log.append(f"Slide images: {len(image_paths)}")
    log.append(f"Slide exporter: {exporter.__class__.__name__}")

    composer = video_composer or FFmpegVideoComposer()
    composer.compose(image_paths, durations, narration_path, video_path, context.config.video.fps, log)
    log.append(f"Video path: {video_path}")
    log.extend(_duration_log(durations))
    write_text(log_path, "\n".join(log) + "\n")

    context.add_artifact("voiceover_txt", voiceover_path)
    context.add_artifact("narration_wav", narration_path)
    context.add_artifact("subtitles_srt", subtitles_path)
    context.add_artifact("video_mp4", video_path)
    context.add_artifact("video_log", log_path)


def run_video_production_for_product(product_dir: Path, config: ProductConfig) -> WorkflowContext:
    context = WorkflowContext(config=config, config_path=product_dir / "config.yaml", run_dir=product_dir)
    run_video_production(context, product_dir=product_dir)
    return context


def estimate_page_durations(notes: list[str], target_seconds: int | None = None) -> list[float]:
    if not notes:
        return [3.0]
    raw = [max(3.0, min(14.0, len(note.strip()) / 5.0)) for note in notes]
    if target_seconds and target_seconds > 0:
        total = sum(raw)
        if total > 0 and total > target_seconds:
            scale = target_seconds / total
            raw = [max(2.0, value * scale) for value in raw]
    return [round(value, 3) for value in raw]


def _default_tts_provider(config: ProductConfig) -> TTSProvider:
    if config.video.narration_path:
        path = Path(config.video.narration_path)
        if path.exists():
            return ProvidedAudioTTSProvider(path)
    return MockTTSProvider()


def _resolve_input_path(context: WorkflowContext, product_dir: Path | None, artifact_name: str, filename: str) -> Path:
    if product_dir:
        path = product_dir / filename
    else:
        path = context.artifacts.get(artifact_name) or context.run_dir / filename
    if not path.exists():
        raise FileNotFoundError(f"Missing required video input: {path}")
    return path


def _duration_log(durations: list[float]) -> list[str]:
    lines = ["Page durations:"]
    for index, duration in enumerate(durations, start=1):
        lines.append(f"- slide {index}: {duration:.2f}s")
    lines.append(f"Total estimated duration: {math.fsum(durations):.2f}s")
    return lines
