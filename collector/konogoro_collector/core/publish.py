"""Turn job records into what the site reads (published/).

Published records are built field by field,
so nothing reaches the site that is not named here:
no raw text, and no hash of it.
"""

from collections.abc import Callable, Iterable, Mapping
from dataclasses import asdict
from typing import Any

from .extract import QUOTE_FIELDS, job_id_for
from .models import Company, RawPosting
from .ports import JobStore, PublishedStore

EXCLUDED_ROLE = "not_engineering"

# Extracted fields left out of the list: long, and only shown on a posting's own page.
DETAIL_ONLY_FIELDS = (*QUOTE_FIELDS, "new_requirements", "new_benefits")


def build_detail(raw: RawPosting, job: Mapping[str, Any], company: Company) -> dict[str, Any]:
    """Everything the site shows for one posting.
    A closed posting keeps its facts and loses its translated body."""
    closed = raw.closed_at is not None
    translation = job["translation"]
    return {
        "schema_version": job["schema_version"],
        "job_id": job["job_id"],
        "status": "closed" if closed else "open",
        "closed_at": raw.closed_at,
        "company": asdict(company),
        "first_seen_at": job["first_seen_at"],
        "baseline": raw.baseline,
        "sources": [
            {"source": source["source"], "source_id": source["source_id"], "url": source["url"]}
            for source in job["sources"]
        ],
        "extracted_at": job["extracted_at"],
        "extraction_model": job["extraction_model"],
        "extracted": dict(job["extracted"]),
        "translation": {"title_ko": translation["title_ko"]} if closed else dict(translation),
    }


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
        "title_ko": detail["translation"]["title_ko"],
        **{
            field: value
            for field, value in detail["extracted"].items()
            if field not in DETAIL_ONLY_FIELDS
        },
    }


def publish_jobs(
    raws: Iterable[RawPosting],
    jobs: JobStore,
    companies: Mapping[str, Company],
    published: PublishedStore,
    report: Callable[[str], None] = print,
) -> int:
    """Returns the number of postings whose company is unknown;
    nothing is written when there are any.
    Postings not extracted yet are skipped,
    so new ones waiting for extraction do not hold back the rest."""
    details: dict[str, dict[str, Any]] = {}
    failures = excluded = waiting = 0
    for raw in raws:
        job_id = job_id_for(raw)
        job = jobs.load(job_id)
        if job is None:
            report(f"{job_id}: not extracted yet")
            waiting += 1
        elif raw.company not in companies:
            report(f"{job_id}: company {raw.company!r} is not in the company list")
            failures += 1
        elif job["extracted"]["role"] == EXCLUDED_ROLE:
            excluded += 1
        else:
            details[job_id] = build_detail(raw, job, companies[raw.company])
    if failures:
        report(f"nothing published: {failures} postings could not be")
        return failures

    index = sorted(
        (build_summary(detail) for detail in details.values()),
        key=lambda summary: (summary["company"], summary["job_id"]),
    )
    published.replace(index, details)
    closed = sum(1 for detail in details.values() if detail["status"] == "closed")
    report(
        f"{len(details)} published ({closed} closed), "
        f"{excluded} left out as {EXCLUDED_ROLE}, {waiting} not extracted yet"
    )
    return 0
