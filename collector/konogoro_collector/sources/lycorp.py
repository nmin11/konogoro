"""LINE Yahoo's own hiring site (www.lycorp.co.jp/ja/recruit/career/job-categories/).

One page lists every mid-career posting with its category and tags,
and each posting is a page of its own. The pages carry no date.

Target options (targets.toml):
    categories  only postings of these categories, as the list names them (エンジニアリング)
"""

import json
import re

from bs4 import BeautifulSoup

from ..core.models import Posting, PostingRef, Target
from ..core.ports import Fetcher, SourceError
from .common import drop_comments, inline_text, sections, to_text

NAME = "lycorp"
LIST_URL = "https://www.lycorp.co.jp/ja/recruit/career/job-categories/"

_POSTING_URL = re.compile(re.escape(LIST_URL) + r"([a-z]{2}\d+)/?")
_RELATED = (".ly-jd-related-lead", ".ly-related-job-list", ".ly-jd-related-all")


class LycorpSource:
    name = NAME

    def __init__(self, fetcher: Fetcher):
        self._fetcher = fetcher
        self._facts: dict[str, list[tuple[str, str]]] = {}

    def scope(self, target: Target) -> str:
        return json.dumps(sorted(target.options.get("categories") or []), ensure_ascii=False)

    def list_postings(self, target: Target) -> list[PostingRef]:
        categories = target.options.get("categories") or []
        refs = {}
        for code, category, tags in parse_list(self._fetcher.get(LIST_URL)):
            if categories and category not in categories:
                continue
            ref = PostingRef(source_id=f"lycorp-{code}", url=f"{LIST_URL}{code}/")
            refs[code] = ref
            self._facts[ref.source_id] = [
                ("カテゴリ", category),
                ("職種・領域", "\n".join(f"- {tag}" for tag in tags)),
            ]
        return list(refs.values())

    def fetch_posting(self, ref: PostingRef) -> Posting:
        return parse_posting(self._fetcher.get(ref.url), self._facts.get(ref.source_id, []))


def parse_list(html: str) -> list[tuple[str, str, list[str]]]:
    """The code, category and tags of every posting on the list.
    A page without any is a failure, not a company without postings."""
    soup = BeautifulSoup(html, "html.parser")
    found = []
    for anchor in soup.select("li > a[href]"):
        match = _POSTING_URL.fullmatch(anchor["href"].strip())
        category = anchor.select_one(".category")
        if not match or category is None:
            continue
        tags = [inline_text(tag) for tag in anchor.parent.select("ul.tag > li")]
        found.append((match.group(1), inline_text(category), [tag for tag in tags if tag]))
    if not found:
        raise SourceError("not the LINE Yahoo posting list")
    return found


def parse_posting(html: str, facts: list[tuple[str, str]] = ()) -> Posting:
    soup = BeautifulSoup(html, "html.parser")
    heading = soup.find("h1")
    article = soup.select_one(".article-inner")
    if heading is None or article is None:
        raise SourceError("not a LINE Yahoo posting page")
    title = inline_text(heading)

    related = article.select_one(_RELATED[0])
    if related is not None and (above := related.find_previous_sibling("h2")) is not None:
        above.decompose()
    for unwanted in article.select(", ".join((".center", ".c-button", "nav", *_RELATED))):
        unwanted.decompose()
    drop_comments(article)
    for label in article.select("tr > th"):
        label.append("：")

    body = to_text(article)
    if not title or not body:
        raise SourceError("posting without a body")
    return Posting(title=title, text=sections(title, list(facts), body), posted_at=None)
