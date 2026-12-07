"""Read duplicates.csv from the data repository.

Each row names a posting (job_id) that repeats another one (same_as),
such as the English edition of a posting that is also up in Japanese.
People confirm the pairs by hand; nothing here looks for them.
The file sits beside the job records because re-extraction rewrites those.
"""

import csv
from pathlib import Path


def read_duplicates(data_dir: Path) -> dict[str, str]:
    path = data_dir / "duplicates.csv"
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as file:
        return {row["job_id"]: row["same_as"] for row in csv.DictReader(file)}
