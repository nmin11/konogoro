"""Read docs/stack.csv, the tech dictionary.

family   the group a technology is reported under
name     the spelling stored in stack fields
same_as  set on a variant: the name it is stored as instead
"""

import csv
from pathlib import Path

from ..core.models import StackEntry


def read_stack_dictionary(path: Path) -> list[StackEntry]:
    with path.open(encoding="utf-8", newline="") as file:
        return [
            StackEntry(row["family"], row["name"], row["same_as"] or None)
            for row in csv.DictReader(file)
        ]
