# Video Production Skill

## Goal

Turn a generated deck plan and PPTX into voiceover text, subtitles, slide images, audio, and an MP4 video that can be reviewed in the Web backend.

## Inputs

- `outputs/{product_slug}/deck_plan.json`
- `outputs/{product_slug}/deck.pptx`
- `outputs/{product_slug}/video_script.md`
- Config fields:
  - `video.duration_seconds`
  - `video.fps`
  - `video.voice_style`
  - `video.narration_path`
  - `video.background_music`
  - `video.aspect_ratio`
  - `video.resolution`
  - `video.subtitles`
- CLI:
  - `sales-agent video --product outputs/{product_slug}`
  - Optional: `--config configs/sample_product.yaml`

## Outputs

Written to `outputs/{product_slug}/`:

- `voiceover.txt`: merged speaker notes for TTS
- `narration.wav`: mock silent narration or user-provided narration copy
- `subtitles.srt`: continuous SRT subtitles
- `slide_images/*.png`: rendered slide images
- `slides.ffconcat`: FFmpeg concat input
- `video.mp4`: final video or placeholder if FFmpeg fails
- `video_production.log`: page durations, provider choices, export status, and video path

## Data Contract

Quality Review consumes:

- `voiceover.txt`
- `subtitles.srt`
- `video.mp4`
- `video_production.log` when video generation fails or produces a placeholder

The Web backend uses:

- `video.mp4` for preview/download
- `subtitles.srt` and `voiceover.txt` for review

## Rules

- Use `deck_plan.json.slides[*].speaker_notes` as the primary narration source.
- Estimate per-slide duration from speaker notes length.
- SRT timestamps must be continuous.
- Subtitle chunks should be short enough for video review.
- Support `16:9` and `9:16`.
- Do not require real TTS or native PPT export for the MVP.

## Failure Handling

- Default `MockTTSProvider` creates silent WAV audio when no real TTS is configured.
- `ProvidedAudioTTSProvider` can use a user-supplied narration file.
- `DeckPlanImageExporter` creates fallback slide images from `deck_plan.json` when PowerPoint or LibreOffice export is unavailable.
- `FFmpegVideoComposer` attempts real MP4 generation.
- If FFmpeg is unavailable or fails, a small placeholder `video.mp4` is written and the reason is recorded in `video_production.log`.
- The workflow remains testable even without external rendering or TTS tools.

## CLI Usage

```bash
sales-agent video --product outputs/示例降噪耳机 --config configs/sample_product.yaml
```

```bash
sales-agent run --config configs/sample_product.yaml --start-from video
```

Skip video in the full workflow:

```bash
sales-agent run --config configs/sample_product.yaml --skip-video
```

## Tests

Run all tests:

```bash
python -m pytest
```

Run Video Production tests only:

```bash
python -m pytest sales_agent/skills/video_production/tests
```
