"""Forkwell Jobs (jobs.forkwell.com), a job board for engineers.

The sitemap lists every posting ever put up, closed ones included, without a date.
A posting page is drawn in the browser from a JSON record, the same one read here.
The record says whether the posting is closed and when it was first published,
so only it can tell whether the posting is collected.
A closed or older posting is reported as not wanted:
the collector remembers it, does not open it again and takes it as no longer listed.

Target options (targets.toml):
    since    only postings first published on or after this day (YYYY-MM-DD)
    min_id   only postings with at least this id. Ids rise with time,
             so this spares opening the records of thousands of old postings
"""

import json
import re
from datetime import datetime, timezone

from ..core.models import Posting, PostingRef, Target
from ..core.ports import Fetcher, NotWanted, SourceError
from .common import JAPAN

NAME = "forkwell"
SITEMAP_URL = "https://s3-ap-northeast-1.amazonaws.com/forkwell/sitemaps/production/jobs/sitemap.xml.gz"
RECORD_URL = "https://jobs.forkwell.com/api/v1/jobs/{id}"

_JOB_URL = re.compile(r"<loc>\s*(https://jobs\.forkwell\.com/[^/<\s]+/jobs/(\d+))\s*</loc>")

# The record's text fields in the order the page shows them, under the page's own headings.
_SECTIONS = (
    ("service_and_product", "仕事概要"),
    ("required_experience_and_skills", "必須の経験・スキル"),
    ("preferred_experience_and_skills", "歓迎する経験・スキル"),
    ("desired_personality", "求める人物像"),
    ("message_for_candidates", "企業からのメッセージ"),
    ("working_condition", "勤務時間・休日休暇"),
    ("insurance", "社会保険・福利厚生など"),
    ("profession_change_scope", "業務内容変更の見込み"),
    ("office_change_scope", "就業場所変更の見込み"),
)
_SALARY_UNITS = {"year": ("年収", "万円"), "month": ("月給", "万円"), "hour": ("時給", "円")}


class ForkwellSource:
    name = NAME

    def __init__(self, fetcher: Fetcher):
        self._fetcher = fetcher
        self._since: str | None = None

    def scope(self, target: Target) -> str:
        return json.dumps([target.options.get("since"), target.options.get("min_id")])

    def list_postings(self, target: Target) -> list[PostingRef]:
        min_id = target.options.get("min_id") or 0
        self._since = target.options.get("since")
        found = _JOB_URL.findall(self._fetcher.get(SITEMAP_URL))
        if not found:
            raise SourceError("no posting in the Forkwell sitemap")
        refs = {
            job_id: PostingRef(source_id=job_id, url=url)
            for url, job_id in found
            if int(job_id) >= min_id
        }
        return [refs[job_id] for job_id in sorted(refs, key=int)]

    def fetch_posting(self, ref: PostingRef) -> Posting:
        return parse_posting(self._fetcher.get(RECORD_URL.format(id=ref.source_id)), self._since)


def parse_posting(record: str, since: str | None = None) -> Posting:
    """Raises NotWanted when the posting is closed or was published before since."""
    try:
        job = json.loads(record)
        state = job["state"]
        title, company = " ".join(job["title"].split()), job["company"]["name"].strip()
    except (AttributeError, ValueError, KeyError, TypeError) as error:
        raise SourceError(f"not a Forkwell posting record: {error!r}") from error

    if state != "published":
        raise NotWanted(f"state {state}")
    posted_at = _japan_day(job.get("published_at"))
    if since and (posted_at is None or posted_at < since):
        raise NotWanted("published before the collected period")

    technology = job.get("technology") or {}
    names = {tag.get("id"): tag.get("translated_name") for tag in job.get("skilltags") or []}
    parts = [
        f"# {title}",
        _section("会社名", company),
        _section("職種", (job.get("profession") or {}).get("name")),
        _section("雇用形態", " / ".join(job.get("employment_types") or [])),
        _section("想定年収", "\n".join(_salary(salary) for salary in job.get("base_salaries") or [])),
        _section("勤務地", job.get("prefecture_name")),
        _section("特徴", " / ".join(tag["name"] for tag in job.get("job_tags") or [])),
        _section("現場で使われている技術", _skills(technology.get("practical_skilltags"), names)),
        _section("現場では使われていない技術", _skills(technology.get("not_practical_skilltags"), names)),
        *(_section(label, job.get(field)) for field, label in _SECTIONS),
        _section("開発環境", _environments(job.get("job_environment_categories"))),
    ]
    text = "\n\n".join(part for part in parts if part).strip() + "\n"
    if "## 仕事概要" not in text:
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


def _salary(salary: dict) -> str:
    low, high = salary.get("min_value"), salary.get("max_value")
    if not low and not high:
        return ""
    name, unit = _SALARY_UNITS.get(salary.get("unit"), (salary.get("unit") or "", ""))
    return f"{name} {low or ''}{unit}〜{high or ''}{unit}".strip()


def _skills(by_category, names: dict) -> str:
    """One line per category the board sorts skills into, such as 言語 and フレームワーク.
    names has the spelling the board shows for a skill, where it has one."""
    if not isinstance(by_category, dict):
        return ""
    lines = []
    for category, tags in by_category.items():
        shown = [
            names.get(tag.get("id")) or tag.get("real_name") or tag.get("name") or "" for tag in tags or []
        ]
        if shown := [name for name in shown if name]:
            lines.append(f"- {category}: {', '.join(shown)}")
    return "\n".join(lines)


def _environments(categories) -> str:
    """The checklist about the team's way of working that the board asks every employer."""
    blocks = []
    for category in categories or []:
        items = [item["name"] for item in category.get("environments") or [] if item.get("name")]
        if items:
            blocks.append("\n".join([f"### {category.get('name')}", "", *(f"- {item}" for item in items)]))
    return "\n\n".join(blocks)


def _japan_day(timestamp) -> str | None:
    if not isinstance(timestamp, (int, float)) or timestamp <= 0:
        return None
    return datetime.fromtimestamp(timestamp, timezone.utc).astimezone(JAPAN).date().isoformat()
