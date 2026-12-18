"""Widely read articles in the data repository.

articles/<month>.json   one record per address, under the month the article appeared

A record keeps the title and count as last listed,
the lists it was on, and the first and last day it was seen on one.
The text of an article is never stored.
"""

import json
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from ..core.models import Article
from .files import JST


class FileArticleStore:
    def __init__(self, data_dir: Path, clock=lambda: datetime.now(timezone.utc)):
        self._dir = data_dir / "articles"
        self._clock = clock
        self._months: dict[str, dict[str, dict]] | None = None
        self._touched: set[str] = set()

    def record(self, articles: Sequence[Article]) -> int:
        today = self._clock().astimezone(JST).date().isoformat()
        months = self._load()
        month_of = {url: month for month, records in months.items() for url in records}
        new = 0
        for article in articles:
            month = month_of.setdefault(article.url, article.posted_at[:7])
            records = months.setdefault(month, {})
            previous = records.get(article.url)
            new += previous is None
            seen_today = previous is not None and previous["last_seen_at"] == today
            categories = set(previous["categories"]) if previous else set()
            records[article.url] = {
                "title": article.title,
                "posted_at": previous["posted_at"] if previous else article.posted_at,
                "first_seen_at": previous["first_seen_at"] if previous else today,
                "last_seen_at": today,
                # Two lists read minutes apart may differ by a bookmark; keep the higher.
                "bookmarks": max(article.bookmarks, previous["bookmarks"] if seen_today else 0),
                "categories": sorted(categories | {article.category}),
            }
            self._touched.add(month)
        return new

    def read_all(self) -> list[dict]:
        """Every article on record, each with its address and the site it is on."""
        return [
            {"url": url, "site": (urlsplit(url).hostname or "").removeprefix("www."), **record}
            for records in self._load().values()
            for url, record in sorted(records.items())
        ]

    def flush(self) -> None:
        if not self._touched:
            return
        self._dir.mkdir(parents=True, exist_ok=True)
        for month in sorted(self._touched):
            content = dict(sorted(self._load()[month].items()))
            (self._dir / f"{month}.json").write_text(
                json.dumps(content, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
        self._touched.clear()

    def _load(self) -> dict[str, dict[str, dict]]:
        if self._months is None:
            self._months = {
                path.stem: json.loads(path.read_text(encoding="utf-8"))
                for path in sorted(self._dir.glob("*.json"))
            }
        return self._months
