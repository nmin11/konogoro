"""Turn job records into what the site reads (published/).

Published records are built field by field,
so nothing reaches the site that is not named here:
no raw text, and no hash of it.

A source whose terms forbid copying or translating its postings is published as facts only:
the values read from the posting and the link to it,
without the translated body and without sentences quoted from the original.
"""

from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import asdict
from datetime import date
from typing import Any

from .changes import FIELDS, change_events
from .extract import QUOTE_FIELDS, job_id_for
from .models import Change, Company, RawPosting
from .ports import JobStore, PublishedStore
from .monthly import monthly_reports, picked_articles
from .monthly_text import text_errors
from .report import weekly_reports

EXCLUDED_ROLE = "not_engineering"

# Extracted fields left out of the list: long, and only shown on a posting's own page.
# So are the parts of the pay: no filter or count reads them yet.
PAY_STRUCTURE_FIELDS = (
    "fixed_overtime",
    "fixed_overtime_hours",
    "fixed_overtime_pay_min",
    "fixed_overtime_pay_max",
    "bonus",
    "bonus_times",
    "bonus_months",
    "retirement_pay",
)
DETAIL_ONLY_FIELDS = (*QUOTE_FIELDS, *PAY_STRUCTURE_FIELDS, "new_requirements", "new_benefits")

# Japanese postings are full of English product names and English ones quote a Japanese company name,
# so the share decides.
# Real postings sit below 0.05 or above 0.4.
JAPANESE_SHARE = 0.2


def text_language(text: str) -> str:
    """The language a posting is written in, "ja" or "en", told from its characters.
    A posting written in Japanese asks for Japanese even when it states no level."""
    # Kana and kanji against the unaccented Latin letters.
    japanese = sum("\u3040" <= char <= "\u30ff" or "\u4e00" <= char <= "\u9fff" for char in text)
    latin = sum(char.isascii() and char.isalpha() for char in text)
    return "ja" if japanese >= JAPANESE_SHARE * (japanese + latin) else "en"


def build_detail(
    raw: RawPosting,
    job: Mapping[str, Any],
    company: Company,
    changes: Sequence[Change] = (),
    facts_only: bool = False,
) -> dict[str, Any]:
    """Everything the site shows for one posting.
    A closed posting keeps its facts and loses its translated body.
    A facts-only posting never has one: its title stays as written,
    and the sentences quoted from the original are left out.
    That it gives pay examples is still told, so the page can send the reader to the original."""
    closed = raw.closed_at is not None
    translation = job["translation"]
    language = text_language(raw.text)
    extracted = dict(job["extracted"])
    # The source's day can change while the text does not, and the job is then not extracted again.
    if raw.posted_at:
        extracted["posted_at"] = raw.posted_at
    if facts_only:
        extracted.update({field: [] for field in QUOTE_FIELDS})
        translation = {"title_ko": extracted["title_ja"]}
    elif closed:
        translation = {"title_ko": translation["title_ko"]}
    return {
        "schema_version": job["schema_version"],
        "job_id": job["job_id"],
        "status": "closed" if closed else "open",
        "closed_at": raw.closed_at,
        "company": asdict(company),
        "first_seen_at": job["first_seen_at"],
        "baseline": raw.baseline,
        "language": language,
        "disclosure": "facts" if facts_only else "full",
        "has_pay_example": bool(job["extracted"].get("pay_example_source_text")),
        "sources": [
            {
                "source": source["source"],
                "source_id": source["source_id"],
                "url": source["url"],
                "language": language,
            }
            for source in job["sources"]
        ],
        "extracted_at": job["extracted_at"],
        "extraction_model": job["extraction_model"],
        "extracted": extracted,
        "translation": dict(translation),
        "reopenings": [asdict(reopening) for reopening in raw.reopenings],
        "changes": change_events(job["extracted"], changes),
    }


def last_date(dates: Iterable[str]) -> str | None:
    return max(dates, default=None)


def build_summary(detail: Mapping[str, Any]) -> dict[str, Any]:
    """The part of a posting that the list, the filters and the counts need."""
    company = detail["company"]
    return {
        "job_id": detail["job_id"],
        "status": detail["status"],
        "closed_at": detail["closed_at"],
        "company": company["name"],
        "company_category": company["category"],
        "first_seen_at": detail["first_seen_at"],
        "baseline": detail["baseline"],
        "language": detail["language"],
        "disclosure": detail["disclosure"],
        "source": detail["sources"][0]["source"],
        "title_ko": detail["translation"]["title_ko"],
        "reopened_at": last_date(past["reopened_at"] for past in detail["reopenings"]),
        **{
            f"{kind}_changed_at": last_date(
                event["date"] for event in detail["changes"] if event["kind"] == kind
            )
            for kind in FIELDS
        },
        **{
            field: value
            for field, value in detail["extracted"].items()
            if field not in DETAIL_ONLY_FIELDS
        },
    }


def merge_duplicates(details: dict[str, dict[str, Any]], duplicates: Mapping[str, str]) -> int:
    """Fold each posting named as a duplicate into the posting it repeats,
    and return how many were folded.
    The kept posting gains the other's link while that one is still open.
    A duplicate stays on its own when the kept posting is not published,
    or has closed while the duplicate is still open, so no open posting is lost."""
    merged = 0
    for job_id, same_as in duplicates.items():
        duplicate, kept = details.get(job_id), details.get(same_as)
        if duplicate is None or kept is None or job_id == same_as:
            continue
        if kept["status"] == "closed" and duplicate["status"] == "open":
            continue
        if duplicate["status"] == "open":
            kept["sources"] = [*kept["sources"], *duplicate["sources"]]
        del details[job_id]
        merged += 1
    return merged


def publish_jobs(
    raws: Iterable[RawPosting],
    jobs: JobStore,
    companies: Mapping[str, Company],
    published: PublishedStore,
    today: date,
    report: Callable[[str], None] = print,
    duplicates: Mapping[str, str] | None = None,
    changes: Mapping[str, Sequence[Change]] | None = None,
    facts_only: Collection[str] = (),
    boards: Collection[str] = (),
    monthly_texts: Mapping[str, Mapping[str, Any]] | None = None,
    articles: Collection[Mapping[str, Any]] = (),
    excluded_sites: Collection[str] = (),
) -> int:
    """Returns the number of postings whose company is unknown;
    nothing is written when there are any.
    Postings not extracted yet are skipped,
    so new ones waiting for extraction do not hold back the rest.
    duplicates maps a posting to the one it repeats (same posting, another language).
    changes are the recorded field changes by job id.
    facts_only names the sources whose postings are published without translation.
    boards names the job boards: their postings carry employers outside the company list,
    which are published by name alone.
    today is the day in Japan;
    weekly and monthly reports are written for the weeks and months that ended before it.
    monthly_texts is the written part of the monthly reports by month;
    a month without text, or with text that is incomplete, is not published.
    articles are the widely read articles on record: each week names the top few,
    and a month names those its text lists. excluded_sites are never named by a week."""
    details: dict[str, dict[str, Any]] = {}
    failures = excluded = waiting = 0
    for raw in raws:
        job_id = job_id_for(raw)
        job = jobs.load(job_id)
        if job is None:
            report(f"{job_id}: not extracted yet")
            waiting += 1
        elif raw.company not in companies and raw.source not in boards:
            report(f"{job_id}: company {raw.company!r} is not in the company list")
            failures += 1
        elif job["extracted"]["role"] == EXCLUDED_ROLE:
            excluded += 1
        else:
            details[job_id] = build_detail(
                raw,
                job,
                companies.get(raw.company) or Company(raw.company, "", False, None, None, None),
                (changes or {}).get(job_id, ()),
                facts_only=raw.source in facts_only,
            )
    if failures:
        report(f"nothing published: {failures} postings could not be")
        return failures
    merged = merge_duplicates(details, duplicates or {})

    index = sorted(
        (build_summary(detail) for detail in details.values()),
        key=lambda summary: (summary["company"], summary["job_id"]),
    )
    events = {job_id: detail["changes"] for job_id, detail in details.items()}
    weekly = weekly_reports(index, today, articles, excluded_sites, events)
    monthly = []
    for numbers in monthly_reports(index, today, boards):
        text = (monthly_texts or {}).get(numbers["month"])
        if text is None:
            report(f"monthly report {numbers['month']}: no text yet, not published")
        elif errors := text_errors(text):
            report(f"monthly report {numbers['month']}: not published: {'; '.join(errors)}")
        else:
            written = {key: value for key, value in text.items() if key != "articles"}
            named = picked_articles(text.get("articles", []), articles)
            monthly.append({**numbers, "text": written, "articles": named})
    published.replace(index, details, weekly, monthly)
    closed = sum(1 for detail in details.values() if detail["status"] == "closed")
    report(
        f"{len(details)} published ({closed} closed), "
        f"{excluded} left out as {EXCLUDED_ROLE}, {merged} merged as duplicates, "
        f"{waiting} not extracted yet, {len(weekly)} weekly and {len(monthly)} monthly reports"
    )
    return 0
