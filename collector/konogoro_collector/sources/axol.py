"""axol hiring pages (job.axol.jp/<path>/job/).

A company's list page names every open posting under its category,
and each posting is a page of labelled fields. The pages carry no date.

Target options (targets.toml):
    path        the company's path on job.axol.jp (hy/c/kddi)
    categories  only postings under these categories, as the list names them
"""

import json
import re

from bs4 import BeautifulSoup

from ..core.models import Posting, PostingRef, Target
from ..core.ports import Fetcher, SourceError
from .common import inline_text, safe_source_id, sections, to_text

NAME = "axol"
BASE_URL = "https://job.axol.jp"


class AxolSource:
    name = NAME

    def __init__(self, fetcher: Fetcher):
        self._fetcher = fetcher

    def scope(self, target: Target) -> str:
        options = target.options
        return json.dumps([options["path"], sorted(options.get("categories") or [])], ensure_ascii=False)

    def list_postings(self, target: Target) -> list[PostingRef]:
        path = target.options["path"].strip("/")
        categories = target.options.get("categories") or []
        slug = path.rsplit("/", 1)[-1]
        detail = f"{BASE_URL}/{path}/job/detail/"

        refs = {}
        for category, url in parse_list(self._fetcher.get(f"{BASE_URL}/{path}/job/list"), detail):
            if categories and category not in categories:
                continue
            refs[url] = PostingRef(source_id=safe_source_id(slug, url.removeprefix(detail), url), url=url)
        return list(refs.values())

    def fetch_posting(self, ref: PostingRef) -> Posting:
        return parse_posting(self._fetcher.get(ref.url))


def parse_list(html: str, detail_url: str) -> list[tuple[str, str]]:
    """The category and address of every posting on the list.
    A page without any is a failure, not a company without postings."""
    soup = BeautifulSoup(html, "html.parser")
    found = []
    for area in soup.select(".offer__list__area"):
        name = area.select_one(".offer__list__category")
        category = inline_text(name) if name else ""
        for anchor in area.select(".offer__list__item a[href]"):
            url = anchor["href"].strip()
            if re.fullmatch(re.escape(detail_url) + r"[\w-]+", url):
                found.append((category, url))
    if not found:
        raise SourceError("not an axol posting list")
    return found


def parse_posting(html: str) -> Posting:
    soup = BeautifulSoup(html, "html.parser")
    heading = soup.select_one(".job__offer__title__text")
    title = inline_text(heading) if heading else ""
    parts = []
    for item in soup.select(".job__offer__detail__item"):
        label = item.select_one(".job__offer__detail__title")
        value = item.select_one(".job__offer__detail__text")
        text = to_text(value) if value else ""
        if text:
            parts.append(f"## {inline_text(label)}\n\n{text}" if label else text)
    if not title or not parts:
        raise SourceError("not an axol posting page")
    return Posting(title=title, text=sections(title, [], "\n\n".join(parts)), posted_at=None)
