from __future__ import annotations

import csv
import json
from pathlib import Path

from sales_agent.schemas.deck import DeckPlan
from sales_agent.schemas.quality import QualityIssue, QualityReport, QualitySection
from sales_agent.schemas.research import ResearchOutput
from sales_agent.skills.sales_copywriting.compliance import RISKY_REPLACEMENTS
from sales_agent.utils.files import write_json, write_text
from sales_agent.workflows.context import WorkflowContext


REQUIRED_FILES = {
    "research.json": "product_data",
    "comparison.csv": "product_data",
    "article.md": "copywriting",
    "video_script.md": "copywriting",
    "deck_plan.json": "deck",
    "deck.pptx": "deck",
    "subtitles.srt": "video",
    "video.mp4": "video",
}


def run_quality_review(context: WorkflowContext, product_dir: Path | None = None, skip_video: bool = False) -> None:
    base_dir = product_dir or context.stage_dir("05_quality")
    base_dir.mkdir(parents=True, exist_ok=True)
    report = build_quality_report(base_dir, skip_video=skip_video, force_human_review=context.config.quality.require_human_review)

    json_path = base_dir / "quality_report.json"
    md_path = base_dir / "quality_report.md"
    write_json(json_path, report.model_dump())
    write_text(md_path, render_quality_markdown(report))

    context.add_artifact("quality_report_json", json_path)
    context.add_artifact("quality_report_md", md_path)


def build_quality_report(base_dir: Path, skip_video: bool = False, force_human_review: bool = False) -> QualityReport:
    missing_files = _missing_files(base_dir, skip_video)
    sections = {
        "product_data": _check_product_data(base_dir),
        "copywriting": _check_copywriting(base_dir),
        "deck": _check_deck(base_dir),
        "video": _check_video(base_dir, skip_video=skip_video),
        "compliance": _check_compliance(base_dir),
    }
    _add_missing_file_issues(sections, missing_files)
    overall_status = _overall_status(sections, missing_files)
    needs_human_review = force_human_review or overall_status != "pass" or bool(_human_review_reasons(sections))
    recommendations = _recommendations(sections, missing_files, skip_video)
    if force_human_review and "Manual review is required by configuration." not in recommendations:
        recommendations.append("Manual review is required by configuration.")
    return QualityReport(
        overall_status=overall_status,
        checks=sections,
        missing_files=missing_files,
        needs_human_review=needs_human_review,
        recommendations=recommendations,
    )


def render_quality_markdown(report: QualityReport) -> str:
    lines = [
        "# Quality Report",
        "",
        f"## Overall Status",
        report.overall_status.upper(),
        "",
        f"## Needs Human Review",
        "YES" if report.needs_human_review else "NO",
        "",
    ]
    if report.missing_files:
        lines.extend(["## Missing Files"])
        lines.extend(f"- `{file}`" for file in report.missing_files)
        lines.append("")

    section_titles = {
        "product_data": "Product Data",
        "copywriting": "Copywriting",
        "deck": "Deck",
        "video": "Video",
        "compliance": "Compliance",
    }
    for key, section in report.checks.items():
        lines.extend([f"## {section_titles.get(key, key)}", f"Status: {section.status.upper()}"])
        if section.issues:
            for issue in section.issues:
                file_text = f" (`{issue.file}`)" if issue.file else ""
                lines.append(f"- {issue.message}{file_text}")
                lines.append(f"  Fix: {issue.recommendation}")
        else:
            lines.append("- No issues found.")
        lines.append("")

    lines.append("## Recommendations")
    for recommendation in report.recommendations:
        lines.append(f"- {recommendation}")
    lines.append("")
    return "\n".join(lines)


def _check_product_data(base_dir: Path) -> QualitySection:
    issues: list[QualityIssue] = []
    research_path = base_dir / "research.json"
    comparison_path = base_dir / "comparison.csv"

    if research_path.exists():
        try:
            research = ResearchOutput.model_validate(json.loads(research_path.read_text(encoding="utf-8")))
            unknown_specs = [name for name, spec in research.specs.items() if spec.value == "unknown" or spec.confidence == "unknown"]
            review_specs = [name for name, spec in research.specs.items() if spec.needs_review]
            if unknown_specs:
                issues.append(
                    QualityIssue(
                        message=f"Unknown product fields: {', '.join(unknown_specs)}.",
                        recommendation="Add reliable sources or keep these fields out of sales claims.",
                        file="research.json",
                    )
                )
            if review_specs:
                issues.append(
                    QualityIssue(
                        message=f"Fields still marked needs_review: {', '.join(review_specs)}.",
                        recommendation="Manually verify these values against official or trusted sources.",
                        file="research.json",
                    )
                )
            if research.conflicts:
                fields = ", ".join(conflict.field for conflict in research.conflicts)
                issues.append(
                    QualityIssue(
                        message=f"Conflicting product fields found: {fields}.",
                        recommendation="Resolve conflicts before publishing or avoid mentioning these values.",
                        file="research.json",
                    )
                )
        except (json.JSONDecodeError, ValueError) as exc:
            issues.append(QualityIssue(message=f"research.json could not be parsed: {exc}", recommendation="Regenerate research.json.", file="research.json"))

    if comparison_path.exists():
        try:
            with comparison_path.open("r", encoding="utf-8-sig", newline="") as file:
                rows = list(csv.DictReader(file))
            if not rows:
                issues.append(QualityIssue(message="comparison.csv has no data rows.", recommendation="Regenerate comparison.csv with at least the product row.", file="comparison.csv"))
        except csv.Error as exc:
            issues.append(QualityIssue(message=f"comparison.csv could not be parsed: {exc}", recommendation="Regenerate comparison.csv.", file="comparison.csv"))

    return _section_from_issues(issues)


def _check_copywriting(base_dir: Path) -> QualitySection:
    issues: list[QualityIssue] = []
    for filename in ["article.md", "video_script.md"]:
        path = base_dir / filename
        if path.exists() and path.stat().st_size == 0:
            issues.append(QualityIssue(message=f"{filename} is empty.", recommendation="Regenerate copywriting output.", file=filename))
    script = base_dir / "video_script.md"
    if script.exists():
        content = script.read_text(encoding="utf-8")
        for required in ["# 视频口播稿", "## 视频信息", "## 分段脚本"]:
            if required not in content:
                issues.append(QualityIssue(message=f"video_script.md is missing section `{required}`.", recommendation="Regenerate video_script.md with the required structure.", file="video_script.md"))
    article = base_dir / "article.md"
    if article.exists():
        content = article.read_text(encoding="utf-8")
        for required in ["## 开场 Hook", "## 购买建议", "## 行动召唤"]:
            if required not in content:
                issues.append(QualityIssue(message=f"article.md is missing section `{required}`.", recommendation="Regenerate article.md with the required sales structure.", file="article.md"))
    return _section_from_issues(issues)


def _check_deck(base_dir: Path) -> QualitySection:
    issues: list[QualityIssue] = []
    deck_plan_path = base_dir / "deck_plan.json"
    deck_path = base_dir / "deck.pptx"
    if deck_plan_path.exists():
        try:
            deck_plan = DeckPlan.model_validate(json.loads(deck_plan_path.read_text(encoding="utf-8")))
            for slide in deck_plan.slides:
                missing = []
                if not slide.title:
                    missing.append("title")
                if not slide.main_message:
                    missing.append("main_message")
                if not slide.speaker_notes:
                    missing.append("speaker_notes")
                if missing:
                    issues.append(
                        QualityIssue(
                            message=f"Slide {slide.slide_index} is missing: {', '.join(missing)}.",
                            recommendation="Regenerate or edit deck_plan.json so every slide has title, main_message, and speaker_notes.",
                            file="deck_plan.json",
                        )
                    )
            if deck_plan.slide_count != len(deck_plan.slides):
                issues.append(
                    QualityIssue(
                        message=f"slide_count is {deck_plan.slide_count}, but slides length is {len(deck_plan.slides)}.",
                        recommendation="Regenerate deck_plan.json so slide_count matches the slides array.",
                        file="deck_plan.json",
                    )
                )
        except (json.JSONDecodeError, ValueError) as exc:
            issues.append(QualityIssue(message=f"deck_plan.json could not be parsed: {exc}", recommendation="Regenerate deck_plan.json.", file="deck_plan.json"))
    if deck_path.exists() and deck_path.stat().st_size < 1024:
        issues.append(QualityIssue(message="deck.pptx is unexpectedly small.", recommendation="Regenerate deck.pptx and verify it opens.", file="deck.pptx"))
    return _section_from_issues(issues)


def _check_video(base_dir: Path, skip_video: bool) -> QualitySection:
    issues: list[QualityIssue] = []
    subtitles = base_dir / "subtitles.srt"
    video = base_dir / "video.mp4"
    log_path = base_dir / "video_production.log"

    if skip_video:
        issues.append(
            QualityIssue(
                message="Video generation was skipped for this run.",
                recommendation="Run without --skip-video before publishing a video asset.",
                file=None,
            )
        )
        return QualitySection(status="warning", issues=issues)

    if subtitles.exists():
        content = subtitles.read_text(encoding="utf-8").strip()
        if "-->" not in content:
            issues.append(QualityIssue(message="subtitles.srt has no valid SRT timeline arrows.", recommendation="Regenerate subtitles.srt from speaker notes.", file="subtitles.srt"))

    if not video.exists():
        reason = _video_missing_reason(log_path)
        issues.append(QualityIssue(message=f"video.mp4 is missing. {reason}", recommendation="Check FFmpeg availability and rerun `sales-agent video`.", file="video.mp4"))
    elif video.stat().st_size == 0:
        issues.append(QualityIssue(message="video.mp4 is empty.", recommendation="Regenerate video.mp4 and inspect video_production.log.", file="video.mp4"))
    elif video.stat().st_size < 128:
        issues.append(QualityIssue(message="video.mp4 looks like a placeholder rather than a rendered video.", recommendation="Install/verify FFmpeg and rerun video production.", file="video.mp4"))

    return _section_from_issues(issues)


def _check_compliance(base_dir: Path) -> QualitySection:
    issues: list[QualityIssue] = []
    for filename in ["article.md", "video_script.md"]:
        path = base_dir / filename
        if not path.exists():
            continue
        content = path.read_text(encoding="utf-8")
        found = [term for term in RISKY_REPLACEMENTS if term in content]
        if found:
            issues.append(
                QualityIssue(
                    message=f"High-risk terms found in {filename}: {', '.join(found)}.",
                    recommendation="Replace high-risk terms with conservative expressions and rerun compliance review.",
                    file=filename,
                )
            )
    compliance_notes = base_dir / "compliance_notes.md"
    if compliance_notes.exists():
        content = compliance_notes.read_text(encoding="utf-8")
        if "未证实" not in content and "unknown" not in content:
            issues.append(
                QualityIssue(
                    message="compliance_notes.md does not clearly mention unverified or unknown claims.",
                    recommendation="Update compliance notes to list unverified claims and manual review points.",
                    file="compliance_notes.md",
                )
            )
    return _section_from_issues(issues)


def _missing_files(base_dir: Path, skip_video: bool) -> list[str]:
    required = REQUIRED_FILES.copy()
    if skip_video:
        required.pop("subtitles.srt", None)
        required.pop("video.mp4", None)
    return [filename for filename in required if not (base_dir / filename).exists() or (base_dir / filename).stat().st_size == 0]


def _add_missing_file_issues(sections: dict[str, QualitySection], missing_files: list[str]) -> None:
    for filename in missing_files:
        section_name = REQUIRED_FILES.get(filename)
        if not section_name:
            continue
        sections[section_name].issues.insert(
            0,
            QualityIssue(
                message=f"Required file is missing or empty: {filename}.",
                recommendation=f"Rerun the stage that generates {filename}.",
                file=filename,
            ),
        )
        sections[section_name].status = "fail"


def _overall_status(sections: dict[str, QualitySection], missing_files: list[str]) -> str:
    if missing_files or any(section.status == "fail" for section in sections.values()):
        return "fail"
    if any(section.status == "warning" for section in sections.values()):
        return "warning"
    return "pass"


def _section_from_issues(issues: list[QualityIssue]) -> QualitySection:
    return QualitySection(status="warning" if issues else "pass", issues=issues)


def _human_review_reasons(sections: dict[str, QualitySection]) -> list[QualityIssue]:
    return [issue for section in sections.values() for issue in section.issues]


def _recommendations(sections: dict[str, QualitySection], missing_files: list[str], skip_video: bool) -> list[str]:
    recommendations: list[str] = []
    if missing_files:
        recommendations.append("Regenerate missing core artifacts before review or publishing.")
    if sections["product_data"].issues:
        recommendations.append("Resolve unknown, needs_review, and conflict fields before using factual claims in copy.")
    if sections["compliance"].issues:
        recommendations.append("Revise copywriting to remove risky or unverifiable expressions.")
    if sections["deck"].issues:
        recommendations.append("Fix deck_plan.json and regenerate deck.pptx before video production.")
    if sections["video"].issues and not skip_video:
        recommendations.append("Inspect video_production.log and rerun video generation.")
    if skip_video:
        recommendations.append("Run the video stage before final publishing.")
    if not recommendations:
        recommendations.append("Artifacts are ready for human review.")
    return recommendations


def _video_missing_reason(log_path: Path) -> str:
    if not log_path.exists():
        return "No video_production.log was found."
    content = log_path.read_text(encoding="utf-8", errors="replace")
    for line in content.splitlines():
        if "FFmpeg unavailable or failed" in line:
            return line
    return "video_production.log exists but does not contain an explicit failure reason."
