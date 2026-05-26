from __future__ import annotations

from workflow_utils import append_log, base_parser, ensure_dirs, read_json, write_json


def main() -> None:
    parser = base_parser("Download only legally available open papers.")
    args = parser.parse_args()

    ensure_dirs()
    candidates = read_json("data/processed/search_candidates.json", {"papers": []})
    manifest = {
        "policy": "Do not bypass paywalls. Download only legal open PDFs or user-provided files.",
        "downloaded": [],
        "manual_queue": [],
        "source_count": len(candidates.get("papers", [])),
    }

    if not args.dry_run:
        write_json("data/processed/download_manifest.json", manifest)
        append_log("logs/agent_actions.log", "download_papers | output=data/processed/download_manifest.json | scaffold")

    print("Download scaffold completed. No PDFs downloaded.")


if __name__ == "__main__":
    main()
