"""Collect raw posting text for every target."""

import threading
from collections import Counter
from collections.abc import Callable, Iterable, Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from .models import Target
from .ports import Gone, NotWanted, RawStore, Source, SourceError

MIN_COVERAGE = 0.9


@dataclass
class _Outcome:
    """What reading one source's targets found."""

    failures: int = 0
    incomplete: set[tuple[str, str]] = field(default_factory=set)
    listed: dict[tuple[str, str], set[str]] = field(default_factory=dict)
    unreliable: set[tuple[str, str]] = field(default_factory=set)
    passed_over: set[tuple[str, str]] = field(default_factory=set)
    thin: Counter[str] = field(default_factory=Counter)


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
    Those found to be outside the scope are remembered and not opened again
    until the scope changes, when each is judged anew.
    They do not count as listed either:
    a board that keeps a closed posting on its list says so only on the posting's page,
    and that is how a collected posting is found closed.
    A listed posting whose page is gone is treated the same:
    the list is behind, which is no failure of the collection.
    Its page is asked for again after a while, in case it was missing only for a moment.

    A target with refresh_every_days has each collected posting fetched again only that often,
    for a board too large to read every day. Its list is still read daily,
    so closures are noticed the same.

    Sources are read side by side, one thread each, and a source's targets in turn:
    the day takes as long as the slowest source, not the sum of them,
    and no site is asked any faster than before.
    """
    targets = list(targets)
    scopes: dict[tuple[str, str], list[str]] = {}
    by_source: dict[str, list[Target]] = {}
    for target in targets:
        source = sources[target.source]
        scopes.setdefault((source.name, target.company), []).append(source.scope(target))
        by_source.setdefault(source.name, []).append(target)
    for (source_name, company), parts in scopes.items():
        store.open_scope(source_name, company, "\n".join(sorted(parts)))

    lock = threading.Lock()
    stop = threading.Event()

    def say(line: str) -> None:
        with lock:
            report(line)

    def read_source(source_targets: list[Target]) -> _Outcome:
        outcome = _Outcome()
        for target in source_targets:
            source = sources[target.source]
            key = (source.name, target.company)
            if stop.is_set():
                outcome.incomplete.add(key)
                continue
            try:
                refs = source.list_postings(target)
            except SourceError as error:
                say(f"{target.company}: list failed: {error}")
                outcome.failures += 1
                outcome.unreliable.add(key)
                outcome.incomplete.add(key)
                continue
            outcome.listed.setdefault(key, set()).update(ref.source_id for ref in refs)
            if getattr(refs, "passed_over", 0):
                outcome.passed_over.add(key)

            counts: Counter[str] = Counter()
            with lock:
                left_out = set(store.left_out(source.name, target.company))
            wanted = [ref for ref in refs if ref.source_id not in left_out]
            refresh = target.options.get("refresh_every_days")
            for ref in wanted[:limit]:
                if stop.is_set():
                    outcome.incomplete.add(key)
                    break
                with lock:
                    recent = bool(refresh) and store.is_recent(source.name, ref, refresh)
                if recent:
                    counts["not due"] += 1
                    continue
                try:
                    posting = source.fetch_posting(ref)
                except NotWanted:
                    with lock:
                        store.leave_out(source.name, target.company, ref)
                    counts["left out"] += 1
                    continue
                except Gone:
                    with lock:
                        store.leave_out(source.name, target.company, ref, gone=True)
                    counts["gone"] += 1
                    continue
                except SourceError as error:
                    say(f"  failed: {ref.url}: {error}")
                    counts["failed"] += 1
                    continue
                with lock:
                    counts[store.save(source.name, ref, target.company, posting)] += 1
                if posting.coverage is not None and posting.coverage < MIN_COVERAGE:
                    say(f"  thin: {ref.url}: kept {posting.coverage:.0%} of the page text")
                    outcome.thin[target.company] += 1

            outcome.failures += counts["failed"]
            if counts["failed"] or len(wanted[:limit]) < len(wanted):
                outcome.incomplete.add(key)
            summary = ", ".join(f"{name} {count}" for name, count in sorted(counts.items()))
            say(f"{target.company}: listed {len(refs)}; {summary or 'nothing fetched'}")
        return outcome

    failures = 0
    incomplete: set[tuple[str, str]] = set()
    listed: dict[tuple[str, str], set[str]] = {}
    unreliable: set[tuple[str, str]] = set()
    passed_over: set[tuple[str, str]] = set()
    thin: Counter[str] = Counter()
    try:
        # Leaving the pool waits for its threads,
        # so on an interruption they are told to stop and the store is flushed only after they have.
        with ThreadPoolExecutor(max_workers=max(len(by_source), 1)) as pool:
            running = [pool.submit(read_source, group) for group in by_source.values()]
            try:
                outcomes = [future.result() for future in running]
            except BaseException:
                stop.set()
                raise
        for outcome in outcomes:
            failures += outcome.failures
            incomplete |= outcome.incomplete
            listed.update(outcome.listed)
            unreliable |= outcome.unreliable
            passed_over |= outcome.passed_over
            thin.update(outcome.thin)

        for key in scopes.keys() - incomplete:
            store.settle_scope(*key)

        for (source_name, company), ids in listed.items():
            if (source_name, company) in unreliable:
                continue
            # A list with nothing on it is taken for a page that was not understood,
            # unless it showed postings that are only not collected.
            read_empty = (source_name, company) in passed_over
            if not ids and not read_empty and store.has_open(source_name, company):
                report(f"{company}: empty list while postings are open; not counted as missing")
                failures += 1
                continue
            if closed := store.record_listing(source_name, company, ids.difference(store.left_out(source_name, company))):
                report(f"{company}: closed {len(closed)}: {', '.join(sorted(closed))}")

        if thin:
            by_company = ", ".join(f"{company} {count}" for company, count in sorted(thin.items()))
            report(f"thin postings, check the parser: {by_company}")
            failures += sum(thin.values())
    finally:
        store.flush()
    return failures
