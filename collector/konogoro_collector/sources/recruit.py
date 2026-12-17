"""Recruit's own hiring site (www.recruit.co.jp/employment/mid-career/position/).

The site lists postings by kind of work, twenty to a page,
and each posting is a page of its own. The pages carry no date.

Target options (targets.toml):
    job_groups  the kinds of work to collect, as the site numbers them in /position/job-<n>/
                (200 is テクノロジー職)
"""

import json
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from ..core.models import Posting, PostingRef, Target
from ..core.ports import Fetcher, SourceError
from .common import drop_comments, inline_text, sections, to_text

NAME = "recruit"
BASE_URL = "https://www.recruit.co.jp/employment/mid-career/position/"
MAX_LIST_PAGES = 10

_POSTING_PATH = re.compile(r"/employment/mid-career/position/jobid-([A-Za-z0-9]+)/?")


class RecruitSource:
    name = NAME

    def __init__(self, fetcher: Fetcher):
        self._fetcher = fetcher
        self._titles: dict[str, str] = {}

    def scope(self, target: Target) -> str:
        return json.dumps(sorted(str(group) for group in target.options["job_groups"]))

    def list_postings(self, target: Target) -> list[PostingRef]:
        refs = {}
        for group in target.options["job_groups"]:
            url = f"{BASE_URL}job-{group}/"
            for page in range(1, MAX_LIST_PAGES + 1):
                found, total = parse_list(self._fetcher.get(url if page == 1 else f"{url}?page={page}"))
                for code, title in found:
                    ref = PostingRef(source_id=f"recruit-{code.lower()}", url=f"{BASE_URL}jobid-{code}/")
                    refs[code] = ref
                    self._titles[ref.source_id] = title
                if not found or len(refs) >= total:
                    break
        return list(refs.values())

    def fetch_posting(self, ref: PostingRef) -> Posting:
        return parse_posting(self._fetcher.get(ref.url), self._titles.get(ref.source_id))


def parse_list(html: str) -> tuple[list[tuple[str, str]], int]:
    """The code and title of every posting on a list page, and how many the whole list holds.
    A page that does not say how many is a failure, not a list without postings."""
    soup = BeautifulSoup(html, "html.parser")
    count = re.search(r"(\d+)\s*件", inline_text(soup))
    if soup.select_one(".position-list_title") is None and count is None:
        raise SourceError("not a Recruit posting list")
    found = []
    for anchor in soup.select("a[href]"):
        match = _POSTING_PATH.fullmatch(urljoin(BASE_URL, anchor["href"]).removeprefix("https://www.recruit.co.jp"))
        title = anchor.select_one(".position-list_title")
        if match and title:
            found.append((match.group(1), inline_text(title)))
    return found, int(count.group(1)) if count else len(found)


def parse_posting(html: str, title: str | None = None) -> Posting:
    soup = BeautifulSoup(html, "html.parser")
    drop_comments(soup)
    # The posting is three sections: the work, the conditions and the selection.
    parts = [to_text(section) for section in soup.select("section.data-text")]
    body = "\n\n".join(part for part in parts if part)
    if title is None:
        heading = soup.select_one("h1.page-title")
        title = inline_text(heading) if heading else ""
    if not title or not body:
        raise SourceError("not a Recruit posting page")
    return Posting(title=title, text=sections(title, [], body), posted_at=None)
