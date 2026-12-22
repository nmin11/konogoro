"""Raw text storage in the data repository.

raw/<source>/<source_id>.txt   posting text, exactly as hashed
raw/<source>/index.json        what the collector knows about each posting
jobs/<job_id>.json             extraction and translation of one posting
published/jobs.json            what the site lists and filters by, one entry per posting
published/jobs/<job_id>.json   what the site shows for one posting
published/reports/weekly/<monday>.json   counts of one finished week
published/reports/monthly/<month>.json   counts of one finished month

An index entry also tracks whether the posting is still listed:
    missed_on    days on which the company's list was read and the posting
                 was not on it; dropped as soon as it is listed again
    closed_at    set once it was missing on CLOSE_AFTER_DAYS days, to the
                 first of those days
    reopenings   earlier closures of a posting that came back
    changed_at   the last day the text was found different from the day before
    posted_at    the day the source gives; a later day given for the same text is not taken
    baseline     first seen on a run whose scope was new, so first_seen_at
                 says nothing about when it was posted

raw/<source>/scopes.json       per company, a hash of the scope last read completely
raw/<source>/left_out.json     listed postings found to be outside the scope or gone:
                               the day, the scope they were judged under, and whether the page was gone.
                               An entry that is only a day was written before scopes were noted
                               and stands for the scope last read completely.
"""

import hashlib
import json
import zlib
from collections.abc import Collection
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from ..core.models import Posting, PostingRef, RawPosting, Reopening, SaveStatus

JST = ZoneInfo("Asia/Tokyo")
CLOSE_AFTER_DAYS = 3
GONE_RETRY_DAYS = 7
SCOPE_MARK_LENGTH = 12


class FileRawStore:
    def __init__(self, data_dir: Path, clock=lambda: datetime.now(timezone.utc)):
        self._raw_dir = data_dir / "raw"
        self._clock = clock
        self._indexes: dict[str, dict[str, dict]] = {}
        self._scopes: dict[str, dict[str, str]] = {}
        self._left_out: dict[str, dict[str, str | dict]] = {}
        self._opened: dict[tuple[str, str], str] = {}

    def save(self, source: str, ref: PostingRef, company: str, posting: Posting) -> SaveStatus:
        now = self._clock()
        today = now.astimezone(JST).date().isoformat()
        digest = hashlib.sha256(posting.text.encode("utf-8")).hexdigest()

        index = self._index(source)
        previous = index.get(ref.source_id)
        if previous is None:
            status = "new"
        elif "closed_at" in previous:
            status = "reopened"
        elif previous["raw_sha256"] != digest:
            status = "changed"
        else:
            status = "unchanged"

        if previous is None or previous["raw_sha256"] != digest:
            directory = self._raw_dir / source
            directory.mkdir(parents=True, exist_ok=True)
            (directory / f"{ref.source_id}.txt").write_text(posting.text, encoding="utf-8")

        # An employer may put a posting up again as it is, which gives it a new day.
        # It is the same posting, open all along, so the day it had stays.
        posted_at = posting.posted_at
        if previous and previous["raw_sha256"] == digest and previous.get("posted_at"):
            posted_at = previous["posted_at"]

        index[ref.source_id] = {
            "company": company,
            "url": ref.url,
            "title": posting.title,
            "posted_at": posted_at,
            "first_seen_at": previous["first_seen_at"] if previous else today,
            "last_seen_at": today,
            "fetched_at": now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "raw_sha256": digest,
        }
        if posting.company:
            index[ref.source_id]["employer"] = posting.company
        baseline = previous.get("baseline") if previous else self._is_new_scope(source, company)
        if baseline:
            index[ref.source_id]["baseline"] = True
        reopenings = list(previous.get("reopenings", [])) if previous else []
        if status == "reopened":
            reopenings.append({"closed_at": previous["closed_at"], "reopened_at": today})
        if reopenings:
            index[ref.source_id]["reopenings"] = reopenings
        if previous and previous["raw_sha256"] != digest:
            index[ref.source_id]["changed_at"] = today
        elif previous and "changed_at" in previous:
            index[ref.source_id]["changed_at"] = previous["changed_at"]
        return status

    def leave_out(self, source: str, company: str, ref: PostingRef, gone: bool = False) -> None:
        entry: dict = {"day": self._clock().astimezone(JST).date().isoformat()}
        if opened := self._opened.get((source, company)):
            entry["scope"] = opened[:SCOPE_MARK_LENGTH]
        if gone:
            entry["gone"] = True
        self._load(self._left_out, source, "left_out.json")[ref.source_id] = entry

    def left_out(self, source: str, company: str) -> Collection[str]:
        opened = self._opened.get((source, company))
        settled = self._scope_index(source).get(company)
        today = self._clock().astimezone(JST).date()
        standing = set()
        for source_id, entry in self._load(self._left_out, source, "left_out.json").items():
            if isinstance(entry, str):
                entry = {"day": entry, "scope": (settled or "")[:SCOPE_MARK_LENGTH]}
            if opened is not None and entry.get("scope") != opened[:SCOPE_MARK_LENGTH]:
                continue
            if entry.get("gone") and (today - date.fromisoformat(entry["day"])).days >= GONE_RETRY_DAYS:
                continue
            standing.add(source_id)
        return standing

    def is_recent(self, source: str, ref: PostingRef, days: int) -> bool:
        entry = self._index(source).get(ref.source_id)
        if entry is None or "closed_at" in entry:
            return False
        fetched = datetime.strptime(entry["fetched_at"], "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=timezone.utc
        )
        # Each posting has one day in every `days` on which it comes due,
        # so a day's share is the same whenever the postings were first fetched.
        # One whose day was missed comes due once it is `days` old.
        today = self._clock().date()
        age = (today - fetched.date()).days
        its_day = (today.toordinal() + zlib.crc32(ref.source_id.encode())) % days == 0
        return age < days and not (its_day and age > 0)

    def open_scope(self, source: str, company: str, scope: str) -> None:
        self._opened[source, company] = hashlib.sha256(scope.encode("utf-8")).hexdigest()

    def settle_scope(self, source: str, company: str) -> None:
        self._scope_index(source)[company] = self._opened[source, company]

    def _is_new_scope(self, source: str, company: str) -> bool:
        opened = self._opened.get((source, company))
        return opened is not None and self._scope_index(source).get(company) != opened

    def has_open(self, source: str, company: str) -> bool:
        return any(
            entry["company"] == company and "closed_at" not in entry
            for entry in self._index(source).values()
        )

    def record_listing(self, source: str, company: str, listed_ids: Collection[str]) -> list[str]:
        today = self._clock().astimezone(JST).date().isoformat()
        closed = []
        for source_id, entry in self._index(source).items():
            if entry["company"] != company or "closed_at" in entry:
                continue
            if source_id in listed_ids:
                entry.pop("missed_on", None)
                continue
            missed_on = entry.setdefault("missed_on", [])
            if today not in missed_on:
                missed_on.append(today)
            if len(missed_on) >= CLOSE_AFTER_DAYS:
                entry["closed_at"] = missed_on[0]
                del entry["missed_on"]
                closed.append(source_id)
        return closed

    def flush(self) -> None:
        for name, by_source in (
            ("index.json", self._indexes),
            ("scopes.json", self._scopes),
            ("left_out.json", self._left_out),
        ):
            for source, content in by_source.items():
                if not content:
                    continue
                directory = self._raw_dir / source
                directory.mkdir(parents=True, exist_ok=True)
                (directory / name).write_text(
                    json.dumps(dict(sorted(content.items())), ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )

    def sources(self) -> list[str]:
        """Every source that has collected postings."""
        if not self._raw_dir.is_dir():
            return []
        return sorted(
            path.name for path in self._raw_dir.iterdir() if (path / "index.json").is_file()
        )

    def read_all(self, source: str) -> list[RawPosting]:
        directory = self._raw_dir / source
        return [
            RawPosting(
                source=source,
                source_id=source_id,
                company=entry.get("employer") or entry["company"],
                url=entry["url"],
                title=entry["title"],
                posted_at=entry["posted_at"],
                first_seen_at=entry["first_seen_at"],
                fetched_at=entry["fetched_at"],
                raw_sha256=entry["raw_sha256"],
                text=(directory / f"{source_id}.txt").read_text(encoding="utf-8"),
                closed_at=entry.get("closed_at"),
                baseline=bool(entry.get("baseline")),
                changed_at=entry.get("changed_at"),
                reopenings=tuple(Reopening(**past) for past in entry.get("reopenings", [])),
            )
            for source_id, entry in sorted(self._index(source).items())
        ]

    def _index(self, source: str) -> dict[str, dict]:
        return self._load(self._indexes, source, "index.json")

    def _scope_index(self, source: str) -> dict[str, str]:
        return self._load(self._scopes, source, "scopes.json")

    def _load(self, cache: dict[str, dict], source: str, name: str) -> dict:
        if source not in cache:
            path = self._raw_dir / source / name
            cache[source] = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        return cache[source]


def _write_json(path: Path, content) -> None:
    path.write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


class FileJobStore:
    def __init__(self, data_dir: Path):
        self._dir = data_dir / "jobs"

    def load(self, job_id: str) -> dict | None:
        path = self._dir / f"{job_id}.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None

    def save(self, job_id: str, job: dict) -> None:
        self._dir.mkdir(parents=True, exist_ok=True)
        _write_json(self._dir / f"{job_id}.json", job)

    def ids(self) -> list[str]:
        return sorted(path.stem for path in self._dir.glob("*.json"))


class FilePublishedStore:
    def __init__(self, data_dir: Path):
        self._dir = data_dir / "published"

    def replace(
        self, index: list[dict], details: dict[str, dict], weekly: list[dict], monthly: list[dict]
    ) -> None:
        self._replace_dir(self._dir / "jobs", details)
        self._replace_dir(
            self._dir / "reports" / "weekly", {report["start"]: report for report in weekly}
        )
        self._replace_dir(
            self._dir / "reports" / "monthly", {report["month"]: report for report in monthly}
        )
        _write_json(self._dir / "jobs.json", index)

    def index(self) -> list[dict]:
        """The list as last published."""
        return json.loads((self._dir / "jobs.json").read_text(encoding="utf-8"))

    @staticmethod
    def _replace_dir(directory: Path, records: dict[str, dict]) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        for path in directory.glob("*.json"):
            if path.stem not in records:
                path.unlink()
        for name, record in records.items():
            _write_json(directory / f"{name}.json", record)
