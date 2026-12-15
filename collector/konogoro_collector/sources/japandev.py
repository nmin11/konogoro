"""Japan Dev (japan-dev.com), a job board of English-friendly tech companies in Japan.

The sitemap lists every posting of every company. A posting page shows,
beside the body, the conditions the board asks every employer for:
salary, where one may apply from, relocation, language levels and seniority.
The day it was posted is in the schema.org JobPosting block;
the day the page shows is the day it was last edited.

A posting that closed stays on the sitemap for a while with a notice on its page.
Such a page is reported as not wanted, which the collector takes as no longer listed.

Target options (targets.toml):
    since   only postings posted on or after this day (YYYY-MM-DD)
"""

import json
import re

from bs4 import BeautifulSoup, Tag

from ..core.models import Posting, PostingRef, Target
from ..core.ports import Fetcher, NotWanted, SourceError
from .common import inline_text, japan_date, sections, to_text

NAME = "japandev"
SITEMAP_URL = "https://japan-dev.com/sitemap.xml"

_SITEMAP = re.compile(r"<sitemap>\s*<loc>\s*(https://japan-dev\.com/[^<\s]+)\s*</loc>")
_JOB_URL = re.compile(r"<loc>\s*(https://japan-dev\.com/jobs/[a-z0-9_-]+/([a-z0-9][a-z0-9_-]*))\s*</loc>")
_SHOWN_DAY = re.compile(r"[A-Z][a-z]+ \d{1,2}, \d{4}")


class JapanDevSource:
    name = NAME

    def __init__(self, fetcher: Fetcher):
        self._fetcher = fetcher
        self._since: str | None = None

    def scope(self, target: Target) -> str:
        return json.dumps([target.options.get("since")])

    def list_postings(self, target: Target) -> list[PostingRef]:
        self._since = target.options.get("since")
        index = self._fetcher.get(SITEMAP_URL)
        refs: dict[str, PostingRef] = {}
        for sitemap_url in _SITEMAP.findall(index) or [SITEMAP_URL]:
            page = index if sitemap_url == SITEMAP_URL else self._fetcher.get(sitemap_url)
            for url, slug in _JOB_URL.findall(page):
                refs[slug] = PostingRef(source_id=slug, url=url)
        if not refs:
            raise SourceError("no posting in the Japan Dev sitemap")
        return [refs[slug] for slug in sorted(refs)]

    def fetch_posting(self, ref: PostingRef) -> Posting:
        return parse_posting(self._fetcher.get(ref.url), self._since)


def parse_posting(html: str, since: str | None = None) -> Posting:
    """Raises NotWanted for a posting that has closed or was posted before since."""
    soup = BeautifulSoup(html, "html.parser")
    title_tag = soup.select_one("h1.job-detail__job-name")
    company_tag = soup.select_one("a.job-logo__company-name")
    body = soup.select_one(".job-detail-main-content .body")
    if title_tag is None or company_tag is None or body is None:
        raise SourceError("not a Japan Dev posting page")
    if soup.select_one(".closed-job-notice") is not None:
        raise NotWanted("closed")

    posted_at = _posted_at(soup)
    if since and (posted_at is None or posted_at < since):
        raise NotWanted("posted before the collected period")

    title, company = inline_text(title_tag), inline_text(company_tag)
    body_text = to_text(body)
    if not body_text:
        raise SourceError("posting without a body")

    remote, summary = "", []
    for item in soup.select("ul.job-detail__summary-list > li"):
        text = inline_text(item)
        if "job-detail__remote" in (item.get("class") or []):
            remote = text
        elif text and not _SHOWN_DAY.fullmatch(text):
            summary.append(text)
    location_tag = soup.select_one(".job-logo__location")
    location = inline_text(location_tag) if location_tag else ""
    employment = next((text for text in reversed(summary) if text != location), "")

    conditions = _lines(soup, ".job-detail-tag-list .main .job-detail-tag-list__tag-desc")
    conditions += _lines(soup, ".job-detail-tag-list .main .requirement")
    languages = _lines(soup, ".job-detail-tag-list .language-box .requirement")
    languages += _lines(soup, ".job-detail-tag-list .language-box .muted-header:not(.requirements)")
    technologies = [
        inline_text(_without(tag, ".sr-only")) for tag in soup.select(".technology-list__technology")
    ]

    text = sections(
        title,
        [
            ("Company", company),
            ("Location", location),
            ("Remote", remote),
            ("Employment type", employment),
            ("Conditions", "\n".join(f"- {line}" for line in conditions)),
            ("Language requirements", "\n".join(f"- {line}" for line in languages)),
            ("Minimum experience", " / ".join(_lines(soup, ".job-detail-tag-list .career-box .requirement"))),
            ("Tags", " / ".join(tag for tag in technologies if tag)),
        ],
        f"## Description\n\n{body_text}",
    )
    return Posting(title=title, text=text, posted_at=posted_at, company=company)


def _lines(soup: BeautifulSoup, selector: str) -> list[str]:
    """The text of each match, without the icons the page decorates it with."""
    lines = []
    for tag in soup.select(selector):
        text = re.sub(r"\s*👍", "", inline_text(tag)).strip()
        text = re.sub(r"¥ (?=\d)", "¥", text)
        if text and text not in lines:
            lines.append(text)
    return lines


def _without(tag: Tag, selector: str) -> Tag:
    for inner in tag.select(selector):
        inner.extract()
    return tag


def _posted_at(soup: BeautifulSoup) -> str | None:
    for script in soup.select('script[type="application/ld+json"]'):
        try:
            data = json.loads(script.string or "")
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict) and data.get("@type") == "JobPosting":
            posted = data.get("datePosted")
            if isinstance(posted, str) and re.match(r"\d{4}-\d{2}-\d{2}", posted):
                return japan_date(posted)
    return None
