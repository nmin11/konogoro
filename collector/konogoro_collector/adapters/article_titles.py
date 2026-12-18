"""Korean titles of articles, in the data repository.

article_titles.json   per address, the title as collected and its translation

Kept apart from articles/, which the collector rewrites daily.
A person may correct a translation here; it stays until the article's title changes.
"""

import json
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any


def _path(data_dir: Path) -> Path:
    return data_dir / "article_titles.json"


def read_article_titles(data_dir: Path) -> dict[str, dict[str, str]]:
    path = _path(data_dir)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def add_article_titles(data_dir: Path, titles: Mapping[str, Mapping[str, str]]) -> None:
    merged = {**read_article_titles(data_dir), **titles}
    _path(data_dir).write_text(
        json.dumps(dict(sorted(merged.items())), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def with_korean_titles(
    articles: Iterable[Mapping[str, Any]], titles: Mapping[str, Mapping[str, str]]
) -> list[dict[str, Any]]:
    """Each article with title_ko when its present title has been translated."""
    return [
        {**article, "title_ko": titles[article["url"]]["title_ko"]}
        if titles.get(article["url"], {}).get("title") == article["title"]
        else dict(article)
        for article in articles
    ]
