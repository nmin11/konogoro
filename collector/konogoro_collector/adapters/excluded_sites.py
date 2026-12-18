"""Read docs/excluded_sites.csv: sites whose pages a report does not name as widely read.

The popular lists mix in news outlets and pages that are no article.
A site stands for every host under it.
"""

import csv
from pathlib import Path


def read_excluded_sites(path: Path) -> set[str]:
    with path.open(encoding="utf-8", newline="") as file:
        return {row["사이트"].strip().lower() for row in csv.DictReader(file)}
