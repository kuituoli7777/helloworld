from __future__ import annotations

import subprocess
import time

from workflow_utils import append_log, base_parser, ensure_dirs, require_manual_approval, write_json


def main() -> None:
    parser = base_parser("Run an approved simulation command.")
    parser.add_argument("--run-id", required=True, help="Unique simulation run ID.")
    parser.add_argument("--command", required=True, help="Approved command to run.")
    parser.add_argument("--estimated-runtime", default="unknown", help="Estimated runtime shown before execution.")
    args = parser.parse_args()

    ensure_dirs()
    print("Simulation preview")
    print(f"Run ID: {args.run_id}")
    print(f"Command: {args.command}")
    print(f"Estimated runtime: {args.estimated_runtime}")
    require_manual_approval(args.yes, "Simulation not run. Re-run with --yes only after user approval.")

    started = time.time()
    result = subprocess.run(args.command, shell=True, capture_output=True, text=True, check=False)
    runtime = round(time.time() - started, 3)
    run_record = {
        "run_id": args.run_id,
        "command": args.command,
        "estimated_runtime": args.estimated_runtime,
        "returncode": result.returncode,
        "stdout": result.stdout,
        "stderr": result.stderr,
        "runtime_seconds": runtime,
    }
    write_json(f"data/simulations/outputs/{args.run_id}_run_record.json", run_record)
    append_log("logs/simulation_runs.log", f"{args.run_id} | command={args.command} | returncode={result.returncode} | runtime={runtime}s")

    if result.returncode != 0:
        raise SystemExit(result.returncode)

    print("Simulation completed.")


if __name__ == "__main__":
    main()
