"""HRMOS company recruiting pages (hrmos.co/pages/<slug>/jobs).

A list page accepts ?category=<id> and filters on the server. A posting page
has the body in article.pg-body and a schema.org JobPosting block.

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
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode, urljoin, urlsplit

from bs4 import BeautifulSoup, NavigableString, Tag

from ..core.models import Posting, PostingRef, Target
from ..core.ports import Fetcher, SourceError

JAPAN = timezone(timedelta(hours=9))

logger = logging.getLogger(__name__)

NAME = "hrmos"
MAX_LIST_PAGES = 20
BASE_URL = "https://hrmos.co/pages"

# Title filters: a posting is kept when its title matches the first pattern
# and not the second. 開発 alone is too broad (事業開発 is a business role),
# and short acronyms must stand alone ("Director" contains "cto").
TITLE_FILTERS = {
    "engineering": (
        re.compile(
            r"エンジニア|プログラマ|アーキテクト|テックリード"
            r"|(?<![事営]業)(?<!商品)(?<!組織)(?<!人材)(?<!店舗)開発"
            r"|サーバ|インフラ|フロントエンド|バックエンド|セキュリティ|機械学習|データサイエンティスト"
            r"|情報システム|情シス|社内SE"
            r"|プロダクトマネージャ|プロジェクトマネージャ"
            r"|(?<![A-Za-z])(?:SRE|CRE|DBRE|QA|CTO|VPoE|iOS|Android|PdM|PjM|PMO)(?![A-Za-z])"
            r"|(?i:engineer|developer|programmer|architect|product manager|project manager)"
        ),
        # Events, new-graduate hiring and non-regular work.
        re.compile(
            r"説明会|選考会|インターン|オープンカンパニー|アルバイト|フリーランス|新卒|\d{2}卒"
        ),
    ),
}

_SAFE_ID = re.compile(r"[a-z0-9][a-z0-9_-]*")
_BLOCK_TAGS = {"p", "div", "section", "table", "tr", "blockquote", "pre"}
_HEADING_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6"}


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
        patterns = [pattern.pattern for pattern in TITLE_FILTERS.get(title_filter, ())]
        return json.dumps(
            [target.options["slug"], sorted(target.options.get("categories") or []), patterns],
            ensure_ascii=False,
        )

    def list_postings(self, target: Target) -> list[PostingRef]:
        """Every posting in the target's categories, following pagination."""
        slug = target.options["slug"]
        title_filter = target.options.get("title_filter")
        if title_filter is not None and title_filter not in TITLE_FILTERS:
            raise SourceError(f"{slug}: unknown title_filter {title_filter!r}")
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
            if total is not None and total != len(found):
                logger.warning(
                    "%s category %s: page says %s postings, found %s",
                    slug, category, total, len(found),
                )
            urls += [url for url in found if url not in urls]
        if title_filter:
            urls = [url for url in urls if title_matches(title_filter, titles.get(url, ""))]
        return [PostingRef(source_id=source_id(slug, url), url=url) for url in urls]

    def fetch_posting(self, ref: PostingRef) -> Posting:
        return parse_posting(self._fetcher.get(ref.url))


def title_matches(title_filter: str, title: str) -> bool:
    wanted, unwanted = TITLE_FILTERS[title_filter]
    return bool(wanted.search(title)) and not unwanted.search(title)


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
    title = _inline_text(title_tag)

    parts = [f"# {title}", *(_to_text(body) for body in bodies)]
    conditions = soup.select_one("article.pg-body section.pg-descriptions")
    if conditions is not None:
        for row in conditions.select("tr"):
            header, cell = row.find("th"), row.find("td")
            if header and cell:
                parts.append(f"## {_inline_text(header)}\n\n{_to_text(cell, keep_newlines=True)}")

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
                return _japan_date(posted)
    return None


def _japan_date(posted: str) -> str:
    """The day in Japan: HRMOS gives the time in UTC, and a morning posting is still yesterday there."""
    try:
        at = datetime.fromisoformat(posted.replace("Z", "+00:00"))
    except ValueError:
        return posted[:10]
    if at.tzinfo is None:
        return posted[:10]
    return at.astimezone(JAPAN).date().isoformat()


def _inline_text(tag: Tag) -> str:
    return re.sub(r"\s+", " ", tag.get_text(" ")).strip()


def _to_text(root: Tag, keep_newlines: bool = False) -> str:
    """Flatten HTML to plain text, keeping headings, list items and line breaks.

    keep_newlines is for table cells, which HRMOS renders with literal newlines.
    """
    text = "".join(_render(child, keep_newlines) for child in root.children)
    lines = [re.sub(r"[ \t\u3000]+$", "", line.lstrip(" \t")) for line in text.split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def _render(node, keep_newlines: bool) -> str:
    if isinstance(node, NavigableString):
        if keep_newlines:
            return re.sub(r"[ \t]+", " ", str(node))
        return re.sub(r"\s+", " ", str(node))
    if not isinstance(node, Tag) or node.name in {"script", "style"}:
        return ""

    name = node.name
    if name == "br":
        return "\n"
    if name in {"ul", "ol"}:
        items = [_list_item(item, keep_newlines) for item in node.find_all("li", recursive=False)]
        return "\n\n" + "\n".join(item for item in items if item) + "\n\n"

    inner = "".join(_render(child, keep_newlines) for child in node.children)
    if name in _HEADING_TAGS:
        return f"\n\n{'#' * max(2, int(name[1]))} {inner.strip()}\n\n"
    if name in _BLOCK_TAGS:
        return f"\n\n{inner}\n\n"
    return inner


def _list_item(item: Tag, keep_newlines: bool) -> str:
    lines = [line for line in _to_text(item, keep_newlines).split("\n") if line.strip()]
    if not lines:
        return ""
    return "\n".join([f"- {lines[0]}", *(f"  {line}" for line in lines[1:])])
