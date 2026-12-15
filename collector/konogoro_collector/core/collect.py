"""Collect raw posting text for every target."""

from collections import Counter
from collections.abc import Callable, Iterable, Mapping

from .models import Target
from .ports import NotWanted, RawStore, Source, SourceError

MIN_COVERAGE = 0.9


def collect(
    targets: Iterable[Target],
    sources: Mapping[str, Source],
    store: RawStore,
    limit: int | None = None,
    report: Callable[[str], None] = print,
) -> int:
    """Returns the number of failures.

    A thin posting, one whose text covers too little of its page,
    is saved like any other but counted as a failure,
    so a parser that has fallen behind the page layout is noticed the day it happens.

    A posting counts as closed only on the evidence of complete lists:
    a company whose list could not be read,
    or came back empty while postings are on record as open,
    is left out of that day's judgement.

    A company's scope is what the collector looks at: its categories and filters.
    Postings first seen under a new scope were mostly open already,
    so the store marks them as baseline until one run reads the scope completely.

    A job board lists postings it cannot filter without opening each one.
    Those found to be outside the scope are remembered and not opened again.
    They do not count as listed either:
    a board that keeps a closed posting on its list says so only on the posting's page,
    and that is how a collected posting is found closed.

    A target with refresh_every_days has each collected posting fetched again only that often,
    for a board too large to read every day. Its list is still read daily,
    so closures are noticed the same.
    """
    targets = list(targets)
    scopes: dict[tuple[str, str], list[str]] = {}
    for target in targets:
        source = sources[target.source]
        scopes.setdefault((source.name, target.company), []).append(source.scope(target))
    for (source_name, company), parts in scopes.items():
        store.open_scope(source_name, company, "\n".join(sorted(parts)))

    failures = 0
    incomplete: set[tuple[str, str]] = set()
    listed: dict[tuple[str, str], set[str]] = {}
    unreliable: set[tuple[str, str]] = set()
    thin: Counter[str] = Counter()
    try:
        for target in targets:
            source = sources[target.source]
            try:
                refs = source.list_postings(target)
            except SourceError as error:
                report(f"{target.company}: list failed: {error}")
                failures += 1
                unreliable.add((source.name, target.company))
                incomplete.add((source.name, target.company))
                continue
            listed.setdefault((source.name, target.company), set()).update(
                ref.source_id for ref in refs
            )

            counts: Counter[str] = Counter()
            left_out = store.left_out(source.name)
            wanted = [ref for ref in refs if ref.source_id not in left_out]
            refresh = target.options.get("refresh_every_days")
            for ref in wanted[:limit]:
                if refresh and store.is_recent(source.name, ref, refresh):
                    counts["not due"] += 1
                    continue
                try:
                    posting = source.fetch_posting(ref)
                except NotWanted:
                    store.leave_out(source.name, ref)
                    counts["left out"] += 1
                    continue
                except SourceError as error:
                    report(f"  failed: {ref.url}: {error}")
                    counts["failed"] += 1
                    continue
                counts[store.save(source.name, ref, target.company, posting)] += 1
                if posting.coverage is not None and posting.coverage < MIN_COVERAGE:
                    report(f"  thin: {ref.url}: kept {posting.coverage:.0%} of the page text")
                    thin[target.company] += 1

            failures += counts["failed"]
            if counts["failed"] or len(wanted[:limit]) < len(wanted):
                incomplete.add((source.name, target.company))
            summary = ", ".join(f"{name} {count}" for name, count in sorted(counts.items()))
            report(f"{target.company}: listed {len(refs)}; {summary or 'nothing fetched'}")

        for key in scopes.keys() - incomplete:
            store.settle_scope(*key)

        for (source_name, company), ids in listed.items():
            if (source_name, company) in unreliable:
                continue
            if not ids and store.has_open(source_name, company):
                report(f"{company}: empty list while postings are open; not counted as missing")
                failures += 1
                continue
            if closed := store.record_listing(source_name, company, ids.difference(store.left_out(source_name))):
                report(f"{company}: closed {len(closed)}: {', '.join(sorted(closed))}")

        if thin:
            by_company = ", ".join(f"{company} {count}" for company, count in sorted(thin.items()))
            report(f"thin postings, check the parser: {by_company}")
            failures += sum(thin.values())
    finally:
        store.flush()
    return failures
