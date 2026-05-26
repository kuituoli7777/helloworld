from __future__ import annotations

from workflow_utils import append_log, base_parser, ensure_dirs, write_json


def main() -> None:
    parser = base_parser("Search candidate papers for a confirmed research direction.")
    parser.add_argument("--query", required=False, default="", help="Research direction or search query.")
    args = parser.parse_args()

    ensure_dirs()
    if not args.query:
        raise SystemExit("Missing --query. Provide the confirmed research direction before searching.")

    candidates = {
        "query": args.query,
        "status": "placeholder",
        "notes": [
            "Integrate paper-search-mcp here for multi-source search.",
            "Integrate semantic-scholar-mcp here for citation graph, related papers, and BibTeX.",
            "No network search has been executed by this scaffold script.",
        ],
        "papers": [],
    }

    if not args.dry_run:
        write_json("data/processed/search_candidates.json", candidates)
        append_log("logs/agent_actions.log", f"search_papers | query={args.query} | output=data/processed/search_candidates.json | scaffold")

    print("Search scaffold completed. No external search executed.")


if __name__ == "__main__":
    main()
