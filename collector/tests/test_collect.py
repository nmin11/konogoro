import ast
import threading
from pathlib import Path

import konogoro_collector.core
from konogoro_collector.core.collect import collect
from konogoro_collector.core.models import Listing, Posting, PostingRef, Target
from konogoro_collector.core.ports import Gone, SourceError


class FakeSource:
    name = "fake"

    def __init__(self, postings: dict[str, dict[str, Posting | None]]):
        self._postings = postings
        self.passed_over: dict[str, int] = {}

    def scope(self, target):
        return target.company

    def list_postings(self, target):
        if target.company not in self._postings:
            raise SourceError("list unavailable")
        refs = [PostingRef(f"id-{url}", url) for url in self._postings[target.company]]
        return Listing(refs, passed_over=self.passed_over.get(target.company, 0))

    def fetch_posting(self, ref):
        for postings in self._postings.values():
            if ref.url in postings:
                if postings[ref.url] is None:
                    raise SourceError("page broken")
                if postings[ref.url] == "gone":
                    raise Gone("404 Not Found")
                return postings[ref.url]
        raise AssertionError(ref)


class FakeStore:
    def __init__(self, open_companies=()):
        self.saved = []
        self.listings = []
        self.open_companies = set(open_companies)
        self.flushed = False
        self.opened = []
        self.settled = []
        self.skipped = set()

    def open_scope(self, source, company, scope):
        self.opened.append((source, company, scope))

    def settle_scope(self, source, company):
        self.settled.append(company)

    def is_recent(self, source, ref, days):
        return False

    def leave_out(self, source, company, ref, gone=False):
        self.skipped.add(ref.source_id)

    def left_out(self, source, company):
        return self.skipped

    def save(self, source, ref, company, posting):
        self.saved.append((source, ref.source_id, company, posting.title))
        return "new"

    def has_open(self, source, company):
        return company in self.open_companies

    def record_listing(self, source, company, listed_ids):
        self.listings.append((source, company, sorted(listed_ids)))
        return ["id-gone"] if company in self.open_companies else []

    def flush(self):
        self.flushed = True


def run(source, targets, store=None, **kwargs):
    store, lines = store or FakeStore(), []
    failures = collect(targets, {"fake": source}, store, report=lines.append, **kwargs)
    return failures, store, lines


def test_saves_every_listed_posting():
    source = FakeSource({"Acme": {"u1": Posting("a", "x", None), "u2": Posting("b", "y", None)}})
    failures, store, lines = run(source, [Target("Acme", "fake")])
    assert failures == 0
    assert store.saved == [("fake", "id-u1", "Acme", "a"), ("fake", "id-u2", "Acme", "b")]
    assert store.flushed
    assert lines == ["Acme: listed 2; new 2"]


def test_a_broken_posting_does_not_stop_the_rest():
    source = FakeSource({"Acme": {"u1": None, "u2": Posting("b", "y", None)}})
    failures, store, _ = run(source, [Target("Acme", "fake")])
    assert failures == 1
    assert [saved[1] for saved in store.saved] == ["id-u2"]


def test_a_listed_posting_whose_page_is_gone_is_left_out_not_failed():
    source = FakeSource({"Acme": {"u1": "gone", "u2": Posting("b", "y", None)}})
    failures, store, lines = run(source, [Target("Acme", "fake")])
    assert failures == 0
    assert lines == ["Acme: listed 2; gone 1, new 1"]
    # Not counted as listed, so a posting collected earlier goes on to close.
    assert store.listings == [("fake", "Acme", ["id-u2"])]
    assert store.settled == ["Acme"]

    # The next day its page is not asked for again.
    _, _, lines = run(source, [Target("Acme", "fake")], store)
    assert lines == ["Acme: listed 2; new 1"]


def test_a_failed_list_skips_only_that_target():
    source = FakeSource({"Acme": {"u1": Posting("a", "x", None)}})
    failures, store, lines = run(source, [Target("Down", "fake"), Target("Acme", "fake")])
    assert failures == 1
    assert [saved[2] for saved in store.saved] == ["Acme"]
    assert lines[0] == "Down: list failed: list unavailable"
    assert store.flushed


def test_records_the_whole_list_even_when_fetches_fail_or_are_limited():
    source = FakeSource({"Acme": {"u1": None, "u2": Posting("b", "y", None)}})
    _, store, _ = run(source, [Target("Acme", "fake")], limit=1)
    assert store.listings == [("fake", "Acme", ["id-u1", "id-u2"])]


def test_a_failed_list_is_not_evidence_of_closing():
    source = FakeSource({"Acme": {"u1": Posting("a", "x", None)}})
    _, store, _ = run(source, [Target("Down", "fake"), Target("Acme", "fake")])
    assert [listing[1] for listing in store.listings] == ["Acme"]


def test_an_empty_list_is_distrusted_while_postings_are_open():
    source = FakeSource({"Acme": {}, "Fresh": {}})
    failures, store, lines = run(
        source, [Target("Acme", "fake"), Target("Fresh", "fake")], FakeStore({"Acme"})
    )
    assert failures == 1
    assert store.listings == [("fake", "Fresh", [])]
    assert lines[-1] == "Acme: empty list while postings are open; not counted as missing"


def test_a_list_left_with_nothing_collected_closes_what_was_open():
    """The company's one engineering posting came down while its other postings stayed up."""
    source = FakeSource({"Acme": {}})
    source.passed_over = {"Acme": 18}
    failures, store, _ = run(source, [Target("Acme", "fake")], FakeStore({"Acme"}))
    assert failures == 0
    assert store.listings == [("fake", "Acme", [])]


def test_reports_closed_postings():
    source = FakeSource({"Acme": {"u1": Posting("a", "x", None)}})
    failures, _, lines = run(source, [Target("Acme", "fake")], FakeStore({"Acme"}))
    assert failures == 0
    assert lines[-1] == "Acme: closed 1: id-gone"


def test_settles_the_scope_only_after_a_complete_run():
    full = {"u1": Posting("a", "x", None), "u2": Posting("b", "y", None)}
    source = FakeSource({"Whole": full, "Broken": {"u3": None}, "Cut": dict(full)})
    targets = [Target(name, "fake") for name in ("Whole", "Broken", "Cut", "Down")]

    _, store, _ = run(source, targets[:2] + targets[3:])
    assert [opened[1] for opened in store.opened] == ["Whole", "Broken", "Down"]
    assert store.settled == ["Whole"]

    _, store, _ = run(source, [targets[2]], limit=1)
    assert store.settled == []


def test_a_thin_posting_is_saved_but_counted_as_a_failure():
    source = FakeSource({"Acme": {"u1": Posting("a", "x", None, coverage=0.2), "u2": Posting("b", "y", None, coverage=1.0)}})
    store, lines = FakeStore(), []
    failures = collect([Target("Acme", "fake")], {"fake": source}, store, report=lines.append)
    assert failures == 1
    assert any("thin" in line and "u1" in line and "20%" in line for line in lines)
    assert "thin postings, check the parser: Acme 1" in lines


def test_limit_caps_postings_per_target():
    source = FakeSource({"Acme": {"u1": Posting("a", "x", None), "u2": Posting("b", "y", None)}})
    _, store, _ = run(source, [Target("Acme", "fake")], limit=1)
    assert len(store.saved) == 1


def test_sources_are_read_side_by_side():
    """Each source waits inside a fetch for the other; read in turn, neither would arrive."""
    together = threading.Barrier(2, timeout=5)

    class Meeting(FakeSource):
        def __init__(self, name, postings):
            super().__init__(postings)
            self.name = name

        def fetch_posting(self, ref):
            together.wait()
            return super().fetch_posting(ref)

    sources = {
        "one": Meeting("one", {"Acme": {"u1": Posting("a", "x", None)}}),
        "two": Meeting("two", {"Board": {"u2": Posting("b", "y", None)}}),
    }
    store, lines = FakeStore(), []
    failures = collect(
        [Target("Acme", "one"), Target("Board", "two")], sources, store, report=lines.append
    )
    assert failures == 0
    assert sorted(saved[:3] for saved in store.saved) == [
        ("one", "id-u1", "Acme"),
        ("two", "id-u2", "Board"),
    ]
    assert sorted(store.settled) == ["Acme", "Board"]


def test_core_imports_nothing_from_the_outside_world():
    """The one structural rule of this package, see core/ports.py."""
    allowed = {"collections", "concurrent", "dataclasses", "datetime", "threading", "typing"}
    for path in Path(konogoro_collector.core.__file__).parent.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                roots = {alias.name.split(".")[0] for alias in node.names}
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                roots = {(node.module or "").split(".")[0]}
            else:
                continue
            assert roots <= allowed, f"{path.name} imports {sorted(roots - allowed)}"
