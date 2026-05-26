from __future__ import annotations

from workflow_utils import append_log, base_parser, ensure_dirs, read_json, write_text


def main() -> None:
    parser = base_parser("Build a gap matrix and stop for human selection of the research question.")
    args = parser.parse_args()

    ensure_dirs()
    summaries = read_json("data/parsed_papers/paper_summaries.json", {"papers": []})
    paper_count = len(summaries.get("papers", []))
    content = f"""# Gap Matrix

Status: scaffold generated.

Parsed paper count: {paper_count}

The workflow must stop here and wait for the user to select a research question.

| Gap ID | Possible Gap | Evidence Paper 1 | Evidence Paper 2 | Evidence Strength | Human Check |
|---|---|---|---|---|---|

"""

    if not args.dry_run:
        write_text("reports/gap_matrix.md", content)
        append_log("logs/agent_actions.log", "build_gap_matrix | output=reports/gap_matrix.md | STOP_FOR_USER_SELECTION")

    print("Gap matrix scaffold completed. Stop and wait for user research-question selection.")


if __name__ == "__main__":
    main()
