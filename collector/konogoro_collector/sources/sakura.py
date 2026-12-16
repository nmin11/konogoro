"""Sakura Internet's own hiring site (www.sakura.ad.jp/recruit/midcareer/).

The postings are written on the site itself: the Talentio pages they link to hold only the form.
One page lists every mid-career posting, and each posting is a page of its own.

Target options (targets.toml):
    title_filter  name of a TITLE_FILTERS entry; only matching titles are collected
"""

import json
import re

from bs4 import BeautifulSoup

from ..core.models import Posting, PostingRef, Target
from ..core.ports import Fetcher, SourceError
from .common import (
    check_title_filter,
    inline_text,
    japan_date,
    sections,
    title_filter_patterns,
    title_matches,
    to_text,
)

NAME = "sakura"
LIST_URL = "https://www.sakura.ad.jp/recruit/midcareer/"

_POSTING_URL = re.compile(re.escape(LIST_URL) + r"(\d+)/?")


class SakuraSource:
    name = NAME

    def __init__(self, fetcher: Fetcher):
        self._fetcher = fetcher

    def scope(self, target: Target) -> str:
        return json.dumps(title_filter_patterns(target.options.get("title_filter")), ensure_ascii=False)

    def list_postings(self, target: Target) -> list[PostingRef]:
        title_filter = target.options.get("title_filter")
        check_title_filter(title_filter, NAME)

        refs = {}
        for number, title in parse_list(self._fetcher.get(LIST_URL)):
            if title_filter and not title_matches(title_filter, title):
                continue
            refs[number] = PostingRef(source_id=f"sakura-{number}", url=f"{LIST_URL}{number}/")
        return list(refs.values())

    def fetch_posting(self, ref: PostingRef) -> Posting:
        return parse_posting(self._fetcher.get(ref.url))


def parse_list(html: str) -> list[tuple[str, str]]:
    """The number and title of every posting on the list.
    A page without any is a failure, not a company without postings."""
    soup = BeautifulSoup(html, "html.parser")
    found = []
    for anchor in soup.select("li.midcareer-details__element__list-item > a[href]"):
        match = _POSTING_URL.fullmatch(anchor["href"].strip())
        title = anchor.select_one(".midcareer-details__element__list-item__title")
        if match and title:
            found.append((match.group(1), inline_text(title)))
    if not found:
        raise SourceError("not the Sakura Internet posting list")
    return found


def parse_posting(html: str) -> Posting:
    soup = BeautifulSoup(html, "html.parser")
    head = soup.select_one("section.md-section._job .md-section__head")
    heading = head.find("h1") if head else None
    if heading is None:
        raise SourceError("not a Sakura Internet posting page")
    title = inline_text(heading)
    tags = [inline_text(tag) for tag in head.select(".md-section__tag-list > li")]
    head.decompose()

    # The work, the conditions and the steps of selection are sections of their own.
    body = "\n\n".join(
        text for section in soup.select("section.md-section") if (text := to_text(section))
    )
    if not body:
        raise SourceError("posting without a body")
    return Posting(
        title=title,
        text=sections(title, [("特徴", "\n".join(f"- {tag}" for tag in tags if tag))], body),
        posted_at=_posted_at(soup),
    )


def _posted_at(soup: BeautifulSoup) -> str | None:
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            record = json.loads(script.string or "")
        except ValueError:
            continue
        if isinstance(record, dict) and record.get("@type") == "JobPosting" and record.get("datePosted"):
            # The site writes the offset without a colon.
            posted = re.sub(r"([+-]\d{2})(\d{2})$", r"\1:\2", record["datePosted"])
            return japan_date(posted)
    return None
