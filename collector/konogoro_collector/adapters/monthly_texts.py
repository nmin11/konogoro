"""The written part of the monthly reports, in the data repository.

reports/monthly/<month>.json   title, summary and notes of one month, checked by a person
"""

import json
from pathlib import Path
from typing import Any


def _path(data_dir: Path, month: str) -> Path:
    return data_dir / "reports" / "monthly" / f"{month}.json"


def read_monthly_texts(data_dir: Path) -> dict[str, dict[str, Any]]:
    """Every month's text by month, "2026-12"."""
    directory = data_dir / "reports" / "monthly"
    return {
        path.stem: json.loads(path.read_text(encoding="utf-8"))
        for path in sorted(directory.glob("*.json"))
    }


def has_monthly_text(data_dir: Path, month: str) -> bool:
    return _path(data_dir, month).exists()


def write_monthly_text(data_dir: Path, month: str, text: dict[str, Any]) -> Path:
    path = _path(data_dir, month)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(text, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path
