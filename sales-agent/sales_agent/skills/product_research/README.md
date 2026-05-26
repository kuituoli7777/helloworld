# Product Research Skill

## Goal

Collect product information from configured URLs or reference texts and convert it into source-aware structured data for downstream copywriting, deck generation, and quality review.

## Inputs

- Config file: `configs/*.yaml`
- Product fields:
  - `product_name` or `product.name`
  - `product_category` or `product.category`
  - `target_audience` or `product.target_audience`
  - `region` or `product.region`
  - `reference_urls` or `product.reference_urls`
  - `reference_texts`
  - `competitor_names` or `product.competitor_names`
- LLM config:
  - `llm.provider`
  - `llm.model`
  - `llm.endpoint`
  - `llm.api_key_env`
- CLI:
  - `sales-agent research --config configs/sample_product.yaml`
  - Also runs as stage 1 of `sales-agent run`

## Outputs

Written to `outputs/{product_slug}/` when run directly:

- `research.json`: structured product data
- `comparison.csv`: flat comparison table for copywriting and deck generation
- `source_report.md`: source summary, warnings, conflicts, and unknown fields
- `raw_sources/`: fetched URL text and configured reference text snapshots

## Data Contract

`research.json` is the source of truth for factual product claims.

Downstream skills use:

- `specs`: price, chipset, screen, camera, battery, charging, weight, storage
- `selling_points`: evidence-backed positive claims
- `weaknesses`: evidence-backed drawbacks
- `competitors`: configured competitor names
- `conflicts`: fields with conflicting source values
- `unknown_fields`: fields that must not be stated as confirmed facts
- `source_urls`: URLs or reference text IDs used by the extractor

`comparison.csv` is consumed by Sales Copywriting and Deck Generation for comparison copy and the PPT comparison table.

## Rules

- Do not invent product parameters.
- If no source supports a field, set `value` to `unknown` and `confidence` to `unknown`.
- If a field needs manual verification, set `needs_review` to `true`.
- If multiple sources disagree, write the issue to `conflicts`.
- Keep source references with extracted facts whenever possible.
- Official or trusted sources should be preferred when a real extractor is implemented.

## Failure Handling

- Default provider is `MockLLMProvider`, so no external API is required.
- `LLMResearchExtractor` calls the configured provider first.
- If the LLM provider fails, returns invalid JSON, or returns no useful data, the skill falls back to `MockResearchExtractor`.
- If URLs cannot be fetched, the warning is written to `source_report.md`; the workflow continues.
- Missing or unsupported facts become `unknown` rather than guessed values.

## CLI Usage

```bash
sales-agent research --config configs/sample_product.yaml
```

```bash
sales-agent run --config configs/sample_product.yaml --start-from research
```

## Tests

Run all tests:

```bash
python -m pytest
```

Run Product Research tests only:

```bash
python -m pytest sales_agent/skills/product_research/tests
```
