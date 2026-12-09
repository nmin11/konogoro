"""The naming table in the data repository: aliases.csv, columns kind,from,to.

kind is "stack" or "entity".
It sits with the data because it grows out of checking extracted postings,
and entity names quote them.
"""

import csv
from pathlib import Path

from ..core.models import Aliases


def read_aliases(data_dir: Path) -> Aliases:
    path = data_dir / "aliases.csv"
    aliases = Aliases(stack={}, entity={})
    if not path.exists():
        return aliases
    with path.open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            table = aliases.stack if row["kind"] == "stack" else aliases.entity
            table[row["from"]] = row["to"]
    return aliases
