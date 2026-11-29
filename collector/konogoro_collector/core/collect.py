"""Collect raw posting text for every target."""

from collections import Counter
from collections.abc import Callable, Iterable, Mapping

from .models import Target
from .ports import RawStore, Source, SourceError


def collect(
    targets: Iterable[Target],
    sources: Mapping[str, Source],
    store: RawStore,
    limit: int | None = None,
    report: Callable[[str], None] = print,
) -> int:
    """Returns the number of failures."""
    failures = 0
    try:
        for target in targets:
            source = sources[target.source]
            try:
                refs = source.list_postings(target)
            except SourceError as error:
                report(f"{target.company}: list failed: {error}")
                failures += 1
                continue

            counts: Counter[str] = Counter()
            for ref in refs[:limit]:
                try:
                    posting = source.fetch_posting(ref)
                except SourceError as error:
                    report(f"  failed: {ref.url}: {error}")
                    counts["failed"] += 1
                    continue
                counts[store.save(source.name, ref, target.company, posting)] += 1

            failures += counts["failed"]
            summary = ", ".join(f"{name} {count}" for name, count in sorted(counts.items()))
            report(f"{target.company}: listed {len(refs)}; {summary or 'nothing fetched'}")
    finally:
        store.flush()
    return failures
