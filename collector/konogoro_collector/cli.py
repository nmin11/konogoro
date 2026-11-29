"""Collect raw posting text into the data repository.

    uv run python -m konogoro_collector.cli --data-dir ../../konogoro-data
"""

import argparse
import logging
import os
import sys
import tomllib
from pathlib import Path

from .adapters.files import FileRawStore
from .adapters.http import PoliteClient
from .core.collect import collect
from .core.models import Target
from .sources.hrmos import HrmosSource

TARGETS_PATH = Path(__file__).resolve().parent.parent / "targets.toml"


def load_targets(path: Path) -> list[Target]:
    """targets.toml has one array of tables per source; company is common,
    every other key is passed to the source as an option."""
    tables = tomllib.loads(path.read_text(encoding="utf-8"))
    return [
        Target(
            company=entry["company"],
            source=source,
            options={key: value for key, value in entry.items() if key != "company"},
        )
        for source, entries in tables.items()
        for entry in entries
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=os.environ.get("KONOGORO_DATA_DIR"),
        help="path to the konogoro-data checkout (or set KONOGORO_DATA_DIR)",
    )
    parser.add_argument("--company", help="collect only this company")
    parser.add_argument("--limit", type=int, help="fetch at most this many postings per company")
    args = parser.parse_args()
    if args.data_dir is None:
        parser.error("--data-dir or KONOGORO_DATA_DIR is required")
    if not args.data_dir.is_dir():
        parser.error(f"data dir does not exist: {args.data_dir}")

    targets = load_targets(TARGETS_PATH)
    if args.company:
        targets = [target for target in targets if target.company == args.company]
        if not targets:
            parser.error(f"no target named {args.company!r}")

    logging.basicConfig(level=logging.WARNING, format="  %(levelname)s: %(message)s")
    client = PoliteClient()
    try:
        sources = {HrmosSource.name: HrmosSource(client)}
        failures = collect(targets, sources, FileRawStore(args.data_dir), limit=args.limit)
    finally:
        client.close()
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
