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
