"""HERP career pages (herp.careers/v1/<slug>).

The company's page lists every open posting on one page.
A posting's page carries the whole posting as a JobPosting record,
with the day it was put up.

Target options (targets.toml):
    slug          the path segment of herp.careers/v1/<slug>
    title_filter  name of a TITLE_FILTERS entry; only matching titles are collected
"""

import hashlib
import json
import re

from bs4 import BeautifulSoup

from ..core.models import Posting, PostingRef, Target
from ..core.ports import Fetcher, SourceError
from .common import (
    check_title_filter,
    html_to_text,
    inline_text,
    japan_date,
    sections,
    title_filter_patterns,
    title_matches,
)

NAME = "herp"
BASE_URL = "https://herp.careers"

_SAFE_ID = re.compile(r"[a-z0-9][a-z0-9_-]*")


class HerpSource:
    name = NAME

    def __init__(self, fetcher: Fetcher):
        self._fetcher = fetcher

    def scope(self, target: Target) -> str:
        options = target.options
        return json.dumps(
            [options["slug"], title_filter_patterns(options.get("title_filter"))],
            ensure_ascii=False,
        )

    def list_postings(self, target: Target) -> list[PostingRef]:
        slug = target.options["slug"]
        title_filter = target.options.get("title_filter")
        check_title_filter(title_filter, slug)

        refs = {}
        for posting_id, title in parse_list(self._fetcher.get(f"{BASE_URL}/v1/{slug}"), slug):
            if title_filter and not title_matches(title_filter, title):
                continue
            url = f"{BASE_URL}/v1/{slug}/{posting_id}"
            refs[posting_id] = PostingRef(source_id=source_id(slug, posting_id, url), url=url)
        return list(refs.values())

    def fetch_posting(self, ref: PostingRef) -> Posting:
        return parse_posting(self._fetcher.get(ref.url))


def source_id(slug: str, posting_id: str, url: str) -> str:
    """Stable id for a posting, safe to use as a file name.
    HERP ids mix upper and lower case, which a file system may not tell apart."""
    if not _SAFE_ID.fullmatch(posting_id):
        posting_id = hashlib.sha256(url.encode()).hexdigest()[:16]
    return f"{slug}-{posting_id}"


def parse_list(html: str, slug: str) -> list[tuple[str, str]]:
    """The id and title of every posting on a company's page.
    A page that is not a HERP career page is a failure, not a company without postings."""
    soup = BeautifulSoup(html, "html.parser")
    if soup.select_one(".career-page-header") is None:
        raise SourceError(f"not a HERP career page: {slug}")
    found = []
    for anchor in soup.select("a.requisition-list-card__header-anchor"):
        match = re.fullmatch(rf"/v1/{re.escape(slug)}/([\w-]+)", anchor.get("href") or "")
        if match:
            found.append((match.group(1), inline_text(anchor)))
    return found


def parse_posting(html: str) -> Posting:
    soup = BeautifulSoup(html, "html.parser")
    record = _job_posting(soup)
    title = " ".join(str(record.get("title") or "").split())
    body = html_to_text(str(record.get("description") or ""))
    # The record opens with the title as a heading of its own.
    lines = body.split("\n")
    if lines and lines[0].lstrip("# ").strip() == title:
        body = "\n".join(lines[1:]).strip()
    if not title or not body:
        raise SourceError("not a HERP posting page")

    company = (record.get("hiringOrganization") or {}).get("name") or ""
    groups = dict.fromkeys(inline_text(tag) for tag in soup.select(".career-page-group-name-tag__text"))
    posted = record.get("datePosted")
    return Posting(
        title=title,
        text=sections(
            title,
            [("会社名", company), ("募集区分", " / ".join(group for group in groups if group))],
            body,
        ),
        posted_at=japan_date(posted) if posted else None,
    )


def _job_posting(soup: BeautifulSoup) -> dict:
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            record = json.loads(script.string or "")
        except ValueError:
            continue
        if isinstance(record, dict) and record.get("@type") == "JobPosting":
            return record
    raise SourceError("not a HERP posting page")
