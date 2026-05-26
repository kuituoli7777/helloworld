from __future__ import annotations

import csv
from datetime import datetime, timezone
from pathlib import Path

from sales_agent.llm_providers.factory import create_llm_provider
from sales_agent.schemas.research import Conflict, ResearchOutput, SpecField
from sales_agent.skills.product_research.extractor import LLMResearchExtractor, ResearchExtractor, SPEC_FIELDS
from sales_agent.skills.product_research.sources import collect_source_documents
from sales_agent.utils.files import write_json, write_text
from sales_agent.workflows.context import WorkflowContext


def run_product_research(
    context: WorkflowContext,
    output_dir: Path | None = None,
    extractor: ResearchExtractor | None = None,
) -> None:
    stage_dir = output_dir or context.stage_dir("01_research")
    stage_dir.mkdir(parents=True, exist_ok=True)
    raw_dir = stage_dir / "raw_sources"
    extractor = extractor or LLMResearchExtractor(create_llm_provider(context.config.llm))

    documents, source_warnings = collect_source_documents(context.config, raw_dir=raw_dir)
    per_document = [extractor.extract_by_document(document) for document in documents if hasattr(extractor, "extract_by_document")]
    extracted = extractor.extract(documents)

    conflicts = _detect_conflicts(per_document) if per_document else []
    for conflict in conflicts:
        if conflict.field in extracted.specs:
            first_source = conflict.sources[0] if conflict.sources else ""
            extracted.specs[conflict.field] = SpecField(
                value="conflict",
                source=first_source,
                confidence="low",
                needs_review=True,
            )

    unknown_fields = [field for field, spec in extracted.specs.items() if spec.value == "unknown"]
    research = ResearchOutput(
        product_name=context.config.product_name,
        product_category=context.config.product_category,
        target_audience=context.config.target_audience,
        region=context.config.region,
        last_updated=datetime.now(timezone.utc).isoformat(),
        specs=extracted.specs,
        selling_points=extracted.selling_points,
        weaknesses=extracted.weaknesses,
        competitors=context.config.competitor_names,
        conflicts=conflicts,
        unknown_fields=unknown_fields,
        source_urls=context.config.reference_urls + [f"reference_text_{i}" for i, _ in enumerate(context.config.reference_texts, start=1)],
    )

    research_path = stage_dir / "research.json"
    comparison_path = stage_dir / "comparison.csv"
    source_report_path = stage_dir / "source_report.md"

    write_json(research_path, research.model_dump())
    _write_comparison_csv(comparison_path, research)
    write_text(source_report_path, _render_source_report(research, source_warnings, len(documents)))

    context.add_artifact("research_json", research_path)
    context.add_artifact("comparison_csv", comparison_path)
    context.add_artifact("source_report_md", source_report_path)


def _detect_conflicts(extractions) -> list[Conflict]:
    conflicts: list[Conflict] = []
    for field in SPEC_FIELDS:
        seen: dict[str, list[str]] = {}
        for extraction in extractions:
            spec = extraction.specs[field]
            if spec.value != "unknown":
                seen.setdefault(spec.value, []).append(spec.source)
        if len(seen) > 1:
            conflicts.append(
                Conflict(
                    field=field,
                    values=list(seen.keys()),
                    sources=[source for sources in seen.values() for source in sources],
                )
            )
    return conflicts


def _write_comparison_csv(path: Path, research: ResearchOutput) -> None:
    specs = research.specs
    row = {
        "product_name": research.product_name,
        "price_range": specs["price_range"].value,
        "chipset": specs["chipset"].value,
        "screen": specs["screen"].value,
        "camera": specs["camera"].value,
        "battery": specs["battery"].value,
        "charging": specs["charging"].value,
        "key_selling_points": " | ".join(item.point for item in research.selling_points),
        "source": ";".join(research.source_urls),
        "needs_review": str(any(spec.needs_review for spec in specs.values())).lower(),
    }
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)


def _render_source_report(research: ResearchOutput, warnings: list[str], document_count: int) -> str:
    lines = [
        "# Source Report",
        "",
        f"- Product: {research.product_name}",
        f"- Documents collected: {document_count}",
        f"- Source URLs/texts: {len(research.source_urls)}",
        "",
        "## Sources",
    ]
    for source in research.source_urls:
        lines.append(f"- {source}")
    if warnings:
        lines.extend(["", "## Warnings"])
        for warning in warnings:
            lines.append(f"- {warning}")
    if research.conflicts:
        lines.extend(["", "## Conflicts"])
        for conflict in research.conflicts:
            lines.append(f"- {conflict.field}: {', '.join(conflict.values)}")
    if research.unknown_fields:
        lines.extend(["", "## Unknown Fields"])
        for field in research.unknown_fields:
            lines.append(f"- {field}")
    lines.append("")
    return "\n".join(lines)
