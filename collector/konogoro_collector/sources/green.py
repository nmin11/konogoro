"""Green (green-japan.com), a job board for the IT industry.

The sitemap lists every open posting of every company, without title or date,
so a posting's own page decides whether it is collected:
its job type category and the day it was last put up.
Pages found to be outside that are remembered by the collector and not read again.
A posting page carries its data as JSON (the __NEXT_DATA__ script).

Postings of this source are published as facts only: see sources/disclosure.py.

Target options (targets.toml):
    job_type_categories  ids of Green's job type categories to collect, such as 190
                         (エンジニア・技術職（システム/ネットワーク）)
    since                only postings put up on or after this day (YYYY-MM-DD)
    min_id               only postings with at least this id. Ids rise with time,
                         so this spares opening the pages of old postings
    refresh_every_days   read by the collector: fetch a collected posting again only this often
"""

import json
import re
from datetime import datetime, timezone

from ..core.models import Posting, PostingRef, Target
from ..core.ports import Fetcher, NotWanted, SourceError
from .common import JAPAN

NAME = "green"
SITEMAP_URL = "https://www.green-japan.com/sitemap/jobs.xml"

_JOB_URL = re.compile(r"<loc>\s*(https://www\.green-japan\.com/company/\d+/job/(\d+))\s*</loc>")
_NEXT_DATA = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.DOTALL)

# The posting's fields in the order the page shows them, under the page's own headings.
_SECTIONS = (
    ("abstract", "概要"),
    ("background", "募集背景"),
    ("detail", "仕事内容"),
    ("qualification", "応募資格"),
    ("acquisition", "この仕事で得られるもの"),
    ("department", "配属部署"),
    ("salaryDetail", "給与詳細"),
    ("address", "勤務地"),
    ("access", "アクセス"),
    ("holiday", "休日/休暇"),
    ("welfare", "待遇・福利厚生"),
    ("acceptance", "受動喫煙対策"),
    ("process", "選考プロセス"),
    ("summary", "その他"),
)


class GreenSource:
    name = NAME

    def __init__(self, fetcher: Fetcher):
        self._fetcher = fetcher
        self._scopes: dict[str, tuple[frozenset[int], str | None]] = {}
        self._scope: tuple[frozenset[int], str | None] = (frozenset(), None)

    def scope(self, target: Target) -> str:
        options = target.options
        return json.dumps(
            [
                sorted(options.get("job_type_categories") or []),
                options.get("since"),
                options.get("min_id"),
            ]
        )

    def list_postings(self, target: Target) -> list[PostingRef]:
        options = target.options
        min_id = options.get("min_id") or 0
        self._scope = (frozenset(options.get("job_type_categories") or []), options.get("since"))
        found = _JOB_URL.findall(self._fetcher.get(SITEMAP_URL))
        if not found:
            raise SourceError("no posting in the Green sitemap")
        refs = {
            job_id: PostingRef(source_id=job_id, url=url)
            for url, job_id in found
            if int(job_id) >= min_id
        }
        return [refs[job_id] for job_id in sorted(refs, key=int)]

    def fetch_posting(self, ref: PostingRef) -> Posting:
        categories, since = self._scope
        return parse_posting(self._fetcher.get(ref.url), categories, since)


def parse_posting(html: str, categories: frozenset[int] = frozenset(), since: str | None = None) -> Posting:
    """Raises NotWanted when the posting is in none of the categories or older than since."""
    match = _NEXT_DATA.search(html)
    try:
        props = json.loads(match.group(1))["props"]["pageProps"]
        job, client = props["jobOffer"], props["client"]
        title, company = " ".join(job["name"].split()), client["fullName"].strip()
    except (AttributeError, ValueError, KeyError, TypeError) as error:
        raise SourceError(f"not a Green posting page: {error!r}") from error

    job_categories = job.get("jobTypeCategories") or []
    if categories and not categories & {category.get("id") for category in job_categories}:
        raise NotWanted("job type category")
    posted_at = _japan_day(job.get("renewedAtTimestamp"))
    if since and (posted_at is None or posted_at < since):
        raise NotWanted("put up before the collected period")

    job_types = [
        job_type["name"] for category in job_categories for job_type in category.get("jobTypes") or []
    ]
    parts = [
        f"# {title}",
        _text(job.get("title")),
        _section("会社名", company),
        _section("職種", " / ".join(job_types)),
        _section("雇用形態", job.get("employmentStatusName")),
        _section("想定年収", _salary(job)),
        _section("勤務地域", " / ".join(area["name"] for area in job.get("areas") or [])),
        _section("スキル", " / ".join(tag["name"] for tag in job.get("tags") or [])),
        _section("特徴", " / ".join(feature["name"] for feature in job.get("features") or [])),
        *(_section(label, job.get(field)) for field, label in _SECTIONS),
        *(
            _section(block.get("subject") or "その他", block.get("body"))
            for block in job.get("freeContents") or []
        ),
    ]
    text = "\n\n".join(part for part in parts if part).strip() + "\n"
    if "## 仕事内容" not in text and "## 応募資格" not in text:
        raise SourceError("posting without a body")
    return Posting(title=title, text=text, posted_at=posted_at, company=company)


def _text(value) -> str:
    if not isinstance(value, str):
        return ""
    lines = [line.rstrip() for line in value.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def _section(label: str, value) -> str:
    body = _text(value)
    return f"## {label}\n\n{body}" if body else ""


def _salary(job: dict) -> str:
    low, high = job.get("minSalary"), job.get("maxSalary")
    if not low and not high:
        return ""
    return f"{low or ''}万円〜{high or ''}万円"


def _japan_day(timestamp) -> str | None:
    if not isinstance(timestamp, (int, float)) or timestamp <= 0:
        return None
    return datetime.fromtimestamp(timestamp, timezone.utc).astimezone(JAPAN).date().isoformat()
