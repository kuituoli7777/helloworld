from __future__ import annotations

from workflow_utils import append_log, base_parser, ensure_dirs, require_manual_approval, write_text


def main() -> None:
    parser = base_parser("Design the minimal simulation experiment after research-question approval.")
    parser.add_argument("--research-question", required=False, default="", help="User-approved research question.")
    args = parser.parse_args()

    ensure_dirs()
    require_manual_approval(
        bool(args.research_question),
        "Missing --research-question. Stop until the user selects a research question from the gap matrix.",
    )

    content = f"""# Experiment Plan

Status: draft scaffold pending user approval.

## Approved Research Question

{args.research_question}

## Minimal Simulation Experiment

Pending concrete research direction and model selection.

## Stop Condition

Stop here and wait for user approval before running any simulation.
"""

    if not args.dry_run:
        write_text("reports/experiment_plan.md", content)
        append_log("logs/agent_actions.log", "design_experiment | output=reports/experiment_plan.md | STOP_FOR_USER_APPROVAL")

    print("Experiment-plan scaffold completed. Stop and wait for user approval.")


if __name__ == "__main__":
    main()
