"""The change record in the data repository: changes.csv, columns job_id,date,field,old,new.

extract adds a row for each followed field that changed with the posting's text.
It sits beside the job records because re-extraction rewrites those,
and as rows so that a change that was not one can be deleted by hand.
"""

import csv
from collections.abc import Sequence
from dataclasses import asdict, fields
from pathlib import Path

from ..core.models import Change

COLUMNS = [field.name for field in fields(Change)]


def _value(text: str) -> str | int | float:
    try:
        number = float(text)
    except ValueError:
        return text
    return int(number) if number.is_integer() else number


class FileChangeLog:
    def __init__(self, data_dir: Path):
        self._path = data_dir / "changes.csv"

    def add(self, changes: Sequence[Change]) -> None:
        is_new = not self._path.exists()
        with self._path.open("a", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, COLUMNS, lineterminator="\n")
            if is_new:
                writer.writeheader()
            writer.writerows(asdict(change) for change in changes)

    def read(self) -> dict[str, list[Change]]:
        """Changes by job id, in the order they were recorded."""
        by_job: dict[str, list[Change]] = {}
        if not self._path.exists():
            return by_job
        with self._path.open(encoding="utf-8", newline="") as file:
            for row in csv.DictReader(file):
                change = Change(
                    row["job_id"], row["date"], row["field"], _value(row["old"]), _value(row["new"])
                )
                by_job.setdefault(change.job_id, []).append(change)
        return by_job
