from __future__ import annotations

from workflow_utils import append_log, base_parser, ensure_dirs, read_json, write_json


PAPER_FIELDS = [
    "title",
    "year",
    "authors",
    "doi_or_url",
    "research_problem",
    "method",
    "data_or_simulation",
    "main_results",
    "limitations",
    "possible_gap",
]


def main() -> None:
    parser = base_parser("Parse papers and summarize each paper into the fixed 10-field schema.")
    args = parser.parse_args()

    ensure_dirs()
    manifest = read_json("data/processed/download_manifest.json", {"downloaded": []})
    summaries = {
        "schema": PAPER_FIELDS,
        "papers": [],
        "source_count": len(manifest.get("downloaded", [])),
    }

    if not args.dry_run:
        write_json("data/parsed_papers/paper_summaries.json", summaries)
        append_log("logs/agent_actions.log", "parse_and_summarize | output=data/parsed_papers/paper_summaries.json | scaffold")

    print("Parse scaffold completed. No full text parsed.")


if __name__ == "__main__":
    main()
