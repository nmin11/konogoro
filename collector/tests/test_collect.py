import ast
from pathlib import Path

import konogoro_collector.core
from konogoro_collector.core.collect import collect
from konogoro_collector.core.models import Posting, PostingRef, Target
from konogoro_collector.core.ports import SourceError


class FakeSource:
    name = "fake"

    def __init__(self, postings: dict[str, dict[str, Posting | None]]):
        self._postings = postings

    def list_postings(self, target):
        if target.company not in self._postings:
            raise SourceError("list unavailable")
        return [PostingRef(f"id-{url}", url) for url in self._postings[target.company]]

    def fetch_posting(self, ref):
        for postings in self._postings.values():
            if ref.url in postings:
                if postings[ref.url] is None:
                    raise SourceError("page broken")
                return postings[ref.url]
        raise AssertionError(ref)


class FakeStore:
    def __init__(self):
        self.saved = []
        self.flushed = False

    def save(self, source, ref, company, posting):
        self.saved.append((source, ref.source_id, company, posting.title))
        return "new"

    def flush(self):
        self.flushed = True


def run(source, targets, **kwargs):
    store, lines = FakeStore(), []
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


def test_a_failed_list_skips_only_that_target():
    source = FakeSource({"Acme": {"u1": Posting("a", "x", None)}})
    failures, store, lines = run(source, [Target("Down", "fake"), Target("Acme", "fake")])
    assert failures == 1
    assert [saved[2] for saved in store.saved] == ["Acme"]
    assert lines[0] == "Down: list failed: list unavailable"
    assert store.flushed


def test_limit_caps_postings_per_target():
    source = FakeSource({"Acme": {"u1": Posting("a", "x", None), "u2": Posting("b", "y", None)}})
    _, store, _ = run(source, [Target("Acme", "fake")], limit=1)
    assert len(store.saved) == 1


def test_core_imports_nothing_from_the_outside_world():
    """The one structural rule of this package, see core/ports.py."""
    allowed = {"collections", "dataclasses", "typing"}
    for path in Path(konogoro_collector.core.__file__).parent.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                roots = {alias.name.split(".")[0] for alias in node.names}
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                roots = {(node.module or "").split(".")[0]}
            else:
                continue
            assert roots <= allowed, f"{path.name} imports {sorted(roots - allowed)}"
