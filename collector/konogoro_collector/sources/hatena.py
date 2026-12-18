"""Hatena Bookmark (b.hatena.ne.jp), where readers in Japan bookmark pages of any site.

The popular list of a category shows, for the last few days,
the pages bookmarked most: company blogs, personal blogs, Zenn, Qiita and news alike.
Each entry carries the number of people who bookmarked it and the day it first was.

Only the development categories under テクノロジー are read;
the category of AI is mostly product news.
A list also takes in pages Hatena filed under another top category, such as games,
and ends with a block of new Hatena Blog posts that is the same on every list.
Neither is kept.

The count API (bookmark.hatenaapis.com) is closed to robots, so counts come from the lists.
"""

import re
from urllib.parse import quote

from bs4 import BeautifulSoup

from ..core.models import Article
from ..core.ports import Fetcher, SourceError
from .common import inline_text

NAME = "hatena"
LIST_URL = "https://b.hatena.ne.jp/hotentry/it/{category}"
CATEGORIES = ("プログラミング", "エンジニア")
TOP_CATEGORY = "テクノロジー"

_SHOWN_DAY = re.compile(r"(\d{4})/(\d{2})/(\d{2})")


class HatenaSource:
    name = NAME

    def __init__(self, fetcher: Fetcher):
        self._fetcher = fetcher

    def list_articles(self) -> list[Article]:
        return [
            article
            for category in CATEGORIES
            for article in parse_list(
                self._fetcher.get(LIST_URL.format(category=quote(category))), category
            )
        ]


def parse_list(html: str, category: str) -> list[Article]:
    soup = BeautifulSoup(html, "html.parser")
    articles = []
    for link in soup.select("h3.entrylist-contents-title > a[href]"):
        item = link.find_parent("li")
        if item is None or link.find_parent(class_="issue-unit") is not None:
            continue
        if link.get("data-entry-category") != TOP_CATEGORY:
            continue
        users = item.select_one(".entrylist-contents-users span")
        day = item.select_one(".entrylist-contents-date")
        shown = _SHOWN_DAY.match(inline_text(day)) if day else None
        title = link.get("title") or inline_text(link)
        if users is None or not inline_text(users).isdigit() or shown is None or not title:
            raise SourceError(f"{category}: entry without a count, a day or a title: {link['href']}")
        articles.append(
            Article(
                url=link["href"],
                title=title,
                posted_at="-".join(shown.groups()),
                bookmarks=int(inline_text(users)),
                category=category,
            )
        )
    if not articles:
        raise SourceError(f"{category}: no entry on the Hatena Bookmark list")
    return articles
