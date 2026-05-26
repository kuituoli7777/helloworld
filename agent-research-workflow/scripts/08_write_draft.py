from __future__ import annotations

from workflow_utils import append_log, base_parser, ensure_dirs, write_text


def main() -> None:
    parser = base_parser("Write a manuscript draft based only on saved evidence and saved results.")
    args = parser.parse_args()

    ensure_dirs()
    content = """# Manuscript Draft

Status: scaffold generated.

This draft may only use saved literature evidence and saved experiment results.

## Title

Pending.

## Abstract

Pending.

## Introduction

Pending saved literature evidence.

## Methods

Pending approved experiment plan and saved simulation parameters.

## Results And Discussion

Pending saved simulation outputs and analysis.

## Conclusions

Pending.

## References

Pending verified BibTeX and saved paper metadata.
"""

    if not args.dry_run:
        write_text("reports/manuscript_draft.md", content)
        append_log("logs/agent_actions.log", "write_draft | output=reports/manuscript_draft.md | scaffold")

    print("Draft scaffold completed.")


if __name__ == "__main__":
    main()
