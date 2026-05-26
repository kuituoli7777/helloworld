# Deck Generation Skill

## Goal

Convert product research and sales copy into a structured deck plan and an editable PowerPoint file for review, narration, and video production.

## Inputs

- `outputs/{product_slug}/research.json`
- `outputs/{product_slug}/comparison.csv`
- `outputs/{product_slug}/article.md`
- `outputs/{product_slug}/video_script.md`
- Config fields:
  - `deck.theme`
  - `deck.aspect_ratio`: `16:9` or `9:16`
  - `deck.slide_count`
  - `deck.include_speaker_notes`
- CLI:
  - `sales-agent deck --product outputs/{product_slug}`
  - Optional: `--config configs/sample_product.yaml`

## Outputs

Written to `outputs/{product_slug}/`:

- `deck_plan.json`: slide-by-slide structured plan
- `deck.pptx`: editable PowerPoint deck built with native PPT text boxes and tables

## Data Contract

Video Production consumes:

- `deck_plan.json.slides[*].speaker_notes` for `voiceover.txt`, subtitles, and page timing
- `deck_plan.json.aspect_ratio` for slide image and video shape
- `deck.pptx` as the intended editable deck artifact

Quality Review consumes:

- `deck_plan.json` to check slide count and required fields
- `deck.pptx` to check that the PPT artifact exists and is non-empty

## Rules

- Generate a real editable PPTX, not a deck made only of images.
- Every slide must include `title`, `main_message`, `bullets`, `speaker_notes`, `visual_suggestion`, and `data_sources`.
- Include at least: cover, pain point, specs, selling point, selling point, comparison, audience, buying advice, and CTA.
- The comparison page must use a native editable PPT table based on `comparison.csv`.
- Do not invent product parameters; reuse data from `research.json` and `comparison.csv`.
- Support both `16:9` and `9:16`.

## Failure Handling

- If source copy is thin, planner uses conservative fallback slide text.
- Unknown or review-needed fields stay visible as review items instead of being turned into confident claims.
- If requested `slide_count` is lower than the default plan, slides are trimmed while preserving CTA.
- If requested `slide_count` is higher, extra selling point slides are inserted.

## CLI Usage

```bash
sales-agent deck --product outputs/示例降噪耳机 --config configs/sample_product.yaml
```

```bash
sales-agent run --config configs/sample_product.yaml --start-from deck
```

## Tests

Run all tests:

```bash
python -m pytest
```

Run Deck Generation tests only:

```bash
python -m pytest sales_agent/skills/deck_generation/tests
```
