"""Read docs/companies.csv, keeping only the columns the site shows.

The blog feed, its check state and the notes are working columns and stay out.
"""

import csv
from pathlib import Path

from ..core.models import Company


def read_companies(path: Path) -> dict[str, Company]:
    with path.open(encoding="utf-8", newline="") as file:
        return {
            row["기업"]: Company(
                name=row["기업"],
                category=row["분류"],
                major=bool(row["주요 기업"]),
                careers_url=row["채용 페이지"] or None,
                remote=row["원격 근무"] or None,
                remote_source=row["원격 근무 출처"] or None,
            )
            for row in csv.DictReader(file)
        }
