import json
from datetime import datetime, timezone

from konogoro_collector.adapters.files import FileJobStore, FileRawStore
from konogoro_collector.core.models import Posting, PostingRef

REF = PostingRef("acme-1", "https://example.com/1")


def posting(text: str) -> Posting:
    return Posting(title="t", text=text, posted_at=None)


def test_tracks_new_changed_unchanged(tmp_path):
    day1 = datetime(2026, 11, 26, 16, 0, tzinfo=timezone.utc)  # Nov 27 in Japan
    day2 = datetime(2026, 11, 28, 1, 0, tzinfo=timezone.utc)

    store = FileRawStore(tmp_path, clock=lambda: day1)
    assert store.save("hrmos", REF, "Acme", posting("a\n")) == "new"
    store.flush()

    store = FileRawStore(tmp_path, clock=lambda: day2)
    assert store.save("hrmos", REF, "Acme", posting("a\n")) == "unchanged"
    assert store.save("hrmos", REF, "Acme", posting("b\n")) == "changed"
    store.flush()

    raw_dir = tmp_path / "raw" / "hrmos"
    assert (raw_dir / "acme-1.txt").read_text(encoding="utf-8") == "b\n"
    entry = json.loads((raw_dir / "index.json").read_text(encoding="utf-8"))["acme-1"]
    assert entry["company"] == "Acme"
    assert entry["url"] == REF.url
    assert entry["first_seen_at"] == "2026-11-27"
    assert entry["last_seen_at"] == "2026-11-28"
    assert entry["fetched_at"] == "2026-11-28T01:00:00Z"


def day(n: int) -> datetime:
    return datetime(2026, 12, n, 0, 0, tzinfo=timezone.utc)


def entry_on(tmp_path, n, listed, save=False) -> tuple[list[str], dict]:
    """One daily run on December n; returns what closed and the stored entry."""
    store = FileRawStore(tmp_path, clock=lambda: day(n))
    if save:
        store.save("hrmos", REF, "Acme", posting("a\n"))
    closed = store.record_listing("hrmos", "Acme", {REF.source_id} if listed else set())
    store.flush()
    index = json.loads((tmp_path / "raw" / "hrmos" / "index.json").read_text(encoding="utf-8"))
    return closed, index[REF.source_id]


def test_closes_after_three_days_off_the_list(tmp_path):
    entry_on(tmp_path, 1, listed=True, save=True)
    entry_on(tmp_path, 2, listed=False)
    entry_on(tmp_path, 2, listed=False)  # a second run on the same day counts once
    closed, entry = entry_on(tmp_path, 3, listed=False)
    assert closed == [] and entry["missed_on"] == ["2026-12-02", "2026-12-03"]
    # December 4: the list could not be read, so nothing is recorded.
    closed, entry = entry_on(tmp_path, 5, listed=False)
    assert closed == ["acme-1"]
    assert entry["closed_at"] == "2026-12-02"
    assert "missed_on" not in entry
    assert entry_on(tmp_path, 6, listed=False)[0] == []
    assert not FileRawStore(tmp_path).has_open("hrmos", "Acme")


def test_being_listed_again_resets_the_count(tmp_path):
    entry_on(tmp_path, 1, listed=True, save=True)
    entry_on(tmp_path, 2, listed=False)
    entry_on(tmp_path, 3, listed=False)
    # Listed again, though the page itself could not be fetched.
    assert "missed_on" not in entry_on(tmp_path, 4, listed=True)[1]
    assert entry_on(tmp_path, 5, listed=False)[0] == []
    assert FileRawStore(tmp_path).has_open("hrmos", "Acme")


def test_other_companies_are_untouched(tmp_path):
    entry_on(tmp_path, 1, listed=True, save=True)
    store = FileRawStore(tmp_path, clock=lambda: day(2))
    assert store.record_listing("hrmos", "Other", set()) == []
    store.flush()
    assert "missed_on" not in entry_on(tmp_path, 2, listed=True)[1]


def test_a_closed_posting_that_returns_is_reopened(tmp_path):
    entry_on(tmp_path, 1, listed=True, save=True)
    for n in (2, 3, 4):
        entry_on(tmp_path, n, listed=False)

    store = FileRawStore(tmp_path, clock=lambda: day(9))
    assert store.save("hrmos", REF, "Acme", posting("a\n")) == "reopened"
    assert store.save("hrmos", REF, "Acme", posting("a\n")) == "unchanged"
    store.flush()

    _, entry = entry_on(tmp_path, 9, listed=True)
    assert "closed_at" not in entry
    assert entry["first_seen_at"] == "2026-12-01"
    assert entry["reopenings"] == [{"closed_at": "2026-12-02", "reopened_at": "2026-12-09"}]


def test_marks_postings_first_seen_under_a_new_scope(tmp_path):
    def run(scope, refs, settle=True):
        store = FileRawStore(tmp_path)
        store.open_scope("hrmos", "Acme", scope)
        for ref in refs:
            store.save("hrmos", ref, "Acme", posting("a\n"))
        if settle:
            store.settle_scope("hrmos", "Acme")
        store.flush()
        index = json.loads((tmp_path / "raw" / "hrmos" / "index.json").read_text(encoding="utf-8"))
        return {source_id for source_id, entry in index.items() if entry.get("baseline")}

    refs = [PostingRef(f"acme-{n}", f"https://example.com/{n}") for n in range(1, 6)]
    # The first run could not read everything, so the next one is still the baseline.
    assert run("engineering", refs[:1], settle=False) == {"acme-1"}
    assert run("engineering", refs[:2]) == {"acme-1", "acme-2"}
    # Same scope, read completely before: a posting that turns up now is new.
    assert run("engineering", refs[:3]) == {"acme-1", "acme-2"}
    # A wider scope brings in postings that were open all along.
    assert run("engineering+design", refs[:4]) == {"acme-1", "acme-2", "acme-4"}
    assert run("engineering+design", refs) == {"acme-1", "acme-2", "acme-4"}


def test_keeps_sources_apart(tmp_path):
    store = FileRawStore(tmp_path)
    store.save("hrmos", REF, "Acme", posting("a\n"))
    store.save("herp", REF, "Acme", posting("a\n"))
    store.flush()
    assert (tmp_path / "raw" / "hrmos" / "index.json").exists()
    assert (tmp_path / "raw" / "herp" / "acme-1.txt").exists()


def test_reads_back_what_was_saved(tmp_path):
    store = FileRawStore(tmp_path, clock=lambda: datetime(2026, 11, 26, 16, 0, tzinfo=timezone.utc))
    store.save("hrmos", REF, "Acme", Posting(title="t", text="本文\n", posted_at="2026-03-24"))
    store.flush()

    (raw,) = FileRawStore(tmp_path).read_all("hrmos")
    assert (raw.source, raw.source_id, raw.company, raw.url) == ("hrmos", "acme-1", "Acme", REF.url)
    assert (raw.text, raw.posted_at, raw.first_seen_at) == ("本文\n", "2026-03-24", "2026-11-27")
    assert raw.fetched_at == "2026-11-26T16:00:00Z"


def test_job_store_round_trip(tmp_path):
    jobs = FileJobStore(tmp_path)
    assert jobs.load("hrmos-acme-1") is None
    jobs.save("hrmos-acme-1", {"job_id": "hrmos-acme-1", "title": "제목"})
    assert jobs.load("hrmos-acme-1") == {"job_id": "hrmos-acme-1", "title": "제목"}
    assert "제목" in (tmp_path / "jobs" / "hrmos-acme-1.json").read_text(encoding="utf-8")
