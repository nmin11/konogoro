"""Talentio hiring pages (open.talentio.com/r/1/c/<company>/pages/<id>).

Talentio has no list of its own that every company uses:
some keep a Talentio page that lists their postings (.../homes/<id>),
others link to each posting from their own hiring site.
Either way the list is a page that names the posting addresses, so a target gives that page.
A list names no titles that can be relied on, so the title filter is applied to the posting itself.

Target options (targets.toml):
    slug          the company's path segment on open.talentio.com
    list_urls     the pages that link to the company's postings
    title_filter  name of a TITLE_FILTERS entry; only matching titles are collected
"""

import html
import json
import re

from bs4 import BeautifulSoup

from ..core.models import Posting, PostingRef, Target
from ..core.ports import Fetcher, NotWanted, SourceError
from .common import (
    check_title_filter,
    sections,
    title_filter_patterns,
    title_matches,
)

NAME = "talentio"
PAGE_URL = "https://open.talentio.com/r/1/c/{slug}/pages/{id}"

_IFRAME = re.compile(r"<iframe\b.*?</iframe>", re.DOTALL | re.IGNORECASE)


class TalentioSource:
    name = NAME

    def __init__(self, fetcher: Fetcher):
        self._fetcher = fetcher
        self._title_filters: dict[str, str | None] = {}

    def scope(self, target: Target) -> str:
        options = target.options
        return json.dumps(
            [
                options["slug"],
                sorted(options["list_urls"]),
                title_filter_patterns(options.get("title_filter")),
            ],
            ensure_ascii=False,
        )

    def list_postings(self, target: Target) -> list[PostingRef]:
        slug = target.options["slug"]
        title_filter = target.options.get("title_filter")
        check_title_filter(title_filter, slug)

        refs = {}
        for list_url in target.options["list_urls"]:
            for posting_id in linked_postings(self._fetcher.get(list_url), slug):
                ref = PostingRef(
                    source_id=f"{slug}-{posting_id}", url=PAGE_URL.format(slug=slug, id=posting_id)
                )
                refs[ref.source_id] = ref
                self._title_filters[ref.source_id] = title_filter
        # One page of several may be empty, such as a role nobody is hired for now.
        # Every page empty means the pages changed their shape:
        # read as "no postings", that would close every open posting of the company.
        if not refs:
            raise SourceError(f"no Talentio postings linked for {slug}")
        return list(refs.values())

    def fetch_posting(self, ref: PostingRef) -> Posting:
        return parse_posting(self._fetcher.get(ref.url), self._title_filters.get(ref.source_id))


def linked_postings(page: str, slug: str) -> list[str]:
    """The ids of the company's postings a page links to, in the order of the page."""
    found = re.findall(
        rf"open\.talentio\.com/r/1/c/{re.escape(slug)}/pages/(\d+)", html.unescape(page)
    )
    return list(dict.fromkeys(found))


def parse_posting(page: str, title_filter: str | None = None) -> Posting:
    """NotWanted when the title is outside the filter."""
    soup = BeautifulSoup(page, "html.parser")
    holder = soup.find(attrs={"data-react-props": True})
    try:
        opening = json.loads(holder["data-react-props"])["recruitmentOpenPage"]
        title = " ".join(opening["name"].split())
        fields = [
            field
            for field in (*opening["requisitionDetails"], *opening["jobDescriptionDetails"])
            if field.get("selected") is not False  # fields the company switched off
        ]
    except (TypeError, ValueError, KeyError, AttributeError) as error:
        raise SourceError(f"not a Talentio posting page: {error!r}") from error
    if title_filter and not title_matches(title_filter, title):
        raise NotWanted("title outside the filter")

    parts = [(" ".join(str(field.get("name") or "").split()), _value(field.get("value"))) for field in fields]
    body = "\n\n".join(f"## {name}\n\n{value}" if name else value for name, value in parts if value)
    if not body:
        raise SourceError("posting without a body")

    record = _job_posting(soup)
    company = (record.get("hiringOrganization") or {}).get("name") or ""
    return Posting(
        title=title,
        text=sections(title, [("会社名", company)], body),
        posted_at=(record.get("datePosted") or None),
    )


def _value(value) -> str:
    """A field's text. Fields are written in Markdown and kept as written; embedded slides are dropped."""
    if isinstance(value, list):
        value = "\n".join(str(item) for item in value)
    text = _IFRAME.sub("", str(value or "")).replace("\r\n", "\n").replace("\t", " ")
    lines = [line.rstrip() for line in text.split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def _job_posting(soup: BeautifulSoup) -> dict:
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            record = json.loads(script.string or "")
        except ValueError:
            continue
        if isinstance(record, dict) and record.get("@type") == "JobPosting":
            return record
    return {}
