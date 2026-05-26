from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]


def now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def ensure_dirs() -> None:
    for rel in [
        "data/raw_papers",
        "data/parsed_papers",
        "data/simulations/inputs",
        "data/simulations/outputs",
        "data/processed",
        "data/figures",
        "reports",
        "logs",
    ]:
        (ROOT / rel).mkdir(parents=True, exist_ok=True)


def append_log(rel_path: str, message: str) -> None:
    path = ROOT / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(f"{now()} | {message}\n")


def read_text(rel_path: str) -> str:
    path = ROOT / rel_path
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8")


def write_text(rel_path: str, content: str) -> None:
    path = ROOT / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def read_json(rel_path: str, default: Any) -> Any:
    path = ROOT / rel_path
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(rel_path: str, data: Any) -> None:
    path = ROOT / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def require_manual_approval(flag: bool, message: str) -> None:
    if not flag:
        raise SystemExit(message)


def base_parser(description: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--dry-run", action="store_true", help="Preview actions without writing derived outputs.")
    parser.add_argument("--yes", action="store_true", help="Confirm this stage when an approval gate allows it.")
    return parser
