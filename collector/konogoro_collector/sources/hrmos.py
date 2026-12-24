"""HRMOS company recruiting pages (hrmos.co/pages/<slug>/jobs).

A list page accepts ?category=<id> and filters on the server.
A posting page has the body in article.pg-body and a schema.org JobPosting block.

Target options (targets.toml):
    slug        company path segment on hrmos.co
    categories  category ids to collect; all postings when omitted
    title_filter  name of a TITLE_FILTERS entry; only postings whose title
                  matches are collected. For companies without categories.
"""

import hashlib
import json
import logging
import re
from dataclasses import dataclass
from urllib.parse import urlencode, urljoin, urlsplit

from bs4 import BeautifulSoup, Tag

from ..core.models import Listing, Posting, PostingRef, Target
from ..core.ports import Fetcher, SourceError
from .common import (
    check_title_filter,
    inline_text,
    japan_date,
    title_filter_patterns,
    title_matches,
    to_text,
)

logger = logging.getLogger(__name__)

NAME = "hrmos"
MAX_LIST_PAGES = 20
BASE_URL = "https://hrmos.co/pages"

_SAFE_ID = re.compile(r"[a-z0-9][a-z0-9_-]*")


@dataclass(frozen=True)
class ListPage:
    job_urls: list[str]
    titles: dict[str, str]
    next_urls: list[str]
    total: int | None


class HrmosSource:
    name = NAME

    def __init__(self, fetcher: Fetcher):
        self._fetcher = fetcher

    def scope(self, target: Target) -> str:
        title_filter = target.options.get("title_filter")
        patterns = title_filter_patterns(title_filter)
        return json.dumps(
            [target.options["slug"], sorted(target.options.get("categories") or []), patterns],
            ensure_ascii=False,
        )

    def list_postings(self, target: Target) -> list[PostingRef]:
        """Every posting in the target's categories, following pagination."""
        slug = target.options["slug"]
        title_filter = target.options.get("title_filter")
        check_title_filter(title_filter, slug)
        urls: list[str] = []
        titles: dict[str, str] = {}
        for category in target.options.get("categories") or [None]:
            queue = [list_url(slug, category)]
            seen_pages: set[str] = set()
            found: list[str] = []
            total = None
            while queue and len(seen_pages) < MAX_LIST_PAGES:
                page_url = queue.pop(0)
                if page_url in seen_pages:
                    continue
                seen_pages.add(page_url)
                page = parse_list(self._fetcher.get(page_url), page_url, slug)
                total = page.total if total is None else total
                found += [url for url in page.job_urls if url not in found]
                titles.update(page.titles)
                queue += [url for url in page.next_urls if url not in seen_pages]
            # A list read short would count the postings it lacks as missing,
            # and after a few days as closed.
            if any(url not in seen_pages for url in queue):
                raise SourceError(f"{slug} category {category}: more than {MAX_LIST_PAGES} list pages")
            if total is not None and len(found) < total:
                raise SourceError(
                    f"{slug} category {category}: page says {total} postings, found {len(found)}"
                )
            if total is not None and total != len(found):
                logger.warning(
                    "%s category %s: page says %s postings, found %s",
                    slug, category, total, len(found),
                )
            urls += [url for url in found if url not in urls]
        shown = len(urls)
        if title_filter:
            urls = [url for url in urls if title_matches(title_filter, titles.get(url, ""))]
        refs = [PostingRef(source_id=source_id(slug, url), url=url) for url in urls]
        return Listing(refs, passed_over=shown - len(refs))

    def fetch_posting(self, ref: PostingRef) -> Posting:
        return parse_posting(self._fetcher.get(ref.url))


def list_url(slug: str, category: str | None = None) -> str:
    url = f"{BASE_URL}/{slug}/jobs"
    return f"{url}?{urlencode({'category': category})}" if category else url


def source_id(slug: str, url: str) -> str:
    """Stable id for a posting URL, safe to use as a file name."""
    job = urlsplit(url).path.rstrip("/").rsplit("/", 1)[-1]
    if not _SAFE_ID.fullmatch(job):
        job = hashlib.sha256(url.encode()).hexdigest()[:16]
    return f"{slug}-{job}"


def parse_list(html: str, page_url: str, slug: str) -> ListPage:
    soup = BeautifulSoup(html, "html.parser")
    job_prefix = f"{BASE_URL}/{slug}/jobs/"

    job_urls, titles = [], {}
    for link in soup.select("li.jsc-joblist-cassette > a[href]"):
        url = urljoin(page_url, link["href"])
        if url.startswith(job_prefix) and url not in job_urls:
            job_urls.append(url)
            heading = link.select_one("h2")
            titles[url] = " ".join(heading.get_text().split()) if heading else ""

    next_urls = [
        urljoin(page_url, link["href"]) for link in soup.select("nav.pg-pagenation a[href]")
    ]

    total_input = soup.select_one("#jsi-total-count")
    count_text = soup.select_one(".pg-count")
    total = None
    if count_text and (match := re.search(r"全\s*(\d+)\s*件", count_text.get_text())):
        total = int(match.group(1))
    elif total_input and total_input.get("value", "").isdigit():
        total = int(total_input["value"])

    return ListPage(job_urls=job_urls, titles=titles, next_urls=next_urls, total=total)


def parse_posting(html: str) -> Posting:
    """Extract the posting itself, leaving out the company profile table,
    which is shared by every posting of the company."""
    soup = BeautifulSoup(html, "html.parser")

    title_tag = soup.select_one("h1.sg-corporate-name")
    bodies = soup.select("article.pg-body section.pg-markdown")
    if title_tag is None or not bodies:
        raise SourceError("not an HRMOS posting page")
    title = inline_text(title_tag)

    parts = [f"# {title}", *(to_text(body) for body in bodies)]
    conditions = soup.select_one("article.pg-body section.pg-descriptions")
    if conditions is not None:
        for row in conditions.select("tr"):
            header, cell = row.find("th"), row.find("td")
            if header and cell:
                parts.append(f"## {inline_text(header)}\n\n{to_text(cell, keep_newlines=True)}")

    text = "\n\n".join(part for part in parts if part).strip() + "\n"
    return Posting(
        title=title,
        text=text,
        posted_at=_posted_at(soup),
        coverage=_coverage(soup, kept="\n\n".join(parts[1:])),
    )


def _coverage(soup: BeautifulSoup, kept: str) -> float | None:
    """Share of the page's posting text that was kept.

    The page side is everything in the article except what is left out on purpose:
    the company profile (every descriptions table after the first) and the apply box.
    Anything else that goes missing lowers the share.
    """
    article = soup.select_one("article.pg-body")
    if article is None:
        return None
    left_out = article.select("section.pg-descriptions")[1:] + article.select("section.pg-apply-box")
    expected = _visible_chars(article) - sum(_visible_chars(section) for section in left_out)
    if expected <= 0:
        return None
    return len(re.sub(r"\s", "", kept)) / expected


def _visible_chars(tag: Tag) -> int:
    texts = (str(node) for node in tag.find_all(string=True) if node.parent.name not in {"script", "style"})
    return len(re.sub(r"\s", "", "".join(texts)))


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
