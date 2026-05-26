# Sales Copywriting Skill

## Goal

Generate a structured sales article, a short-video voiceover script, and compliance notes from reviewed product research data without adding unsupported factual claims.

## Inputs

- `outputs/{product_slug}/research.json`
- `outputs/{product_slug}/comparison.csv`
- Config fields:
  - `writing.style`: `rational_review`, `hard_sell`, `lifestyle_seeding`, `comparison_decision`
  - `writing.platform`
  - `writing.duration_seconds`
  - `writing.cta_strength`
  - `writing.avoid_words`
  - `target_audience`
  - `llm.*`
- CLI:
  - `sales-agent write --product outputs/{product_slug}`
  - Optional: `--config configs/sample_product.yaml`

## Outputs

Written to `outputs/{product_slug}/`:

- `article.md`: structured sales article
- `video_script.md`: segmented voiceover script
- `compliance_notes.md`: risky expression checks, unverified claims, and replacement suggestions

## Data Contract

Deck Generation consumes:

- `article.md` for section-level messages and copy direction
- `video_script.md` for spoken narrative structure
- `research.json` for factual constraints
- `comparison.csv` for comparison slide data

Video Production later uses `deck_plan.json` speaker notes, which are influenced by this skill's article and script.

## Rules

- Do not introduce key parameters absent from `research.json`.
- Treat `unknown`, `low`, and `needs_review` fields as unverified.
- Use conservative phrasing for uncertain data, such as "from current sources" or "needs verification".
- Avoid high-risk expressions such as `最强`, `第一`, `全网最低`, `百分百`, `永久有效`, `闭眼买`.
- Keep article sections predictable for downstream parsing.
- Keep `video_script.md` segmented and suitable for narration.

## Failure Handling

- Default provider is `MockLLMProvider`.
- `LLMCopywriter` attempts to call the configured LLM provider.
- If the provider fails, returns non-JSON, or omits required fields, the skill falls back to `TemplateCopywriter`.
- `sanitize_text` replaces known high-risk terms and records replacements in compliance notes.
- Unknown product fields are not written as confirmed claims.

## CLI Usage

```bash
sales-agent write --product outputs/示例降噪耳机 --config configs/sample_product.yaml
```

```bash
sales-agent run --config configs/sample_product.yaml --start-from write
```

## Tests

Run all tests:

```bash
python -m pytest
```

Run Sales Copywriting tests only:

```bash
python -m pytest sales_agent/skills/sales_copywriting/tests
```
