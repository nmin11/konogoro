"""Workable job sites, read through the public list a company's own page loads
(apply.workable.com/api/v1/widget/accounts/<account>?details=true).

One request returns every posting of the account with its body,
so listing keeps the postings and fetching reads them back.

Target options (targets.toml):
    account           the path segment of apply.workable.com/<account>
    title_filter      name of a TITLE_FILTERS entry; only matching titles are collected
    countries         only postings in one of these countries;
                      for accounts that cover more countries than Japan
    skip_departments  postings of these departments are left out,
                      such as one that holds new-graduate hiring and internships
"""

import json

from ..core.models import Posting, PostingRef, Target
from ..core.ports import Fetcher, SourceError
from .common import (
    check_title_filter,
    html_to_text,
    sections,
    title_filter_patterns,
    title_matches,
)

NAME = "workable"
API_URL = "https://apply.workable.com/api/v1/widget/accounts/{account}?details=true"


class WorkableSource:
    name = NAME

    def __init__(self, fetcher: Fetcher):
        self._fetcher = fetcher
        self._postings: dict[str, Posting] = {}

    def scope(self, target: Target) -> str:
        options = target.options
        return json.dumps(
            [
                options["account"],
                sorted(options.get("countries") or []),
                sorted(options.get("skip_departments") or []),
                title_filter_patterns(options.get("title_filter")),
            ],
            ensure_ascii=False,
        )

    def list_postings(self, target: Target) -> list[PostingRef]:
        account = target.options["account"]
        title_filter = target.options.get("title_filter")
        countries = target.options.get("countries") or []
        skipped = target.options.get("skip_departments") or []
        check_title_filter(title_filter, account)

        refs = []
        for job in parse_jobs(self._fetcher.get(API_URL.format(account=account))):
            if title_filter and not title_matches(title_filter, job["title"]):
                continue
            if countries and job.get("country") not in countries:
                continue
            if job.get("department") in skipped:
                continue
            ref = PostingRef(source_id=f"{account}-{job['shortcode'].lower()}", url=job["url"])
            self._postings[ref.source_id] = to_posting(job)
            refs.append(ref)
        return refs

    def fetch_posting(self, ref: PostingRef) -> Posting:
        try:
            return self._postings[ref.source_id]
        except KeyError:
            raise SourceError(f"not on the account's list: {ref.url}") from None


def parse_jobs(body: str) -> list[dict]:
    try:
        jobs = json.loads(body)["jobs"]
        for job in jobs:
            job["shortcode"], job["title"], job["url"]
    except (ValueError, KeyError, TypeError) as error:
        raise SourceError(f"not a Workable posting list: {error!r}") from error
    return jobs


def places(job: dict) -> list[str]:
    """Every place of the posting, the first one from the posting itself."""
    spots = [job, *(spot for spot in job.get("locations") or [] if not spot.get("hidden"))]
    names = [
        ", ".join(part for part in (spot.get("city"), spot.get("state") or spot.get("region"), spot.get("country")) if part)
        for spot in spots
    ]
    return list(dict.fromkeys(name for name in names if name))


def to_posting(job: dict) -> Posting:
    body = html_to_text(job.get("description") or "")
    if not body:
        raise SourceError(f"posting without a body: {job['url']}")
    title = " ".join(job["title"].split())
    return Posting(
        title=title,
        text=sections(
            title,
            [
                ("Location", " / ".join(places(job))),
                ("Remote", "Yes" if job.get("telecommuting") else ""),
                ("Department", job.get("department") or ""),
                ("Function", job.get("function") or ""),
                ("Employment type", job.get("employment_type") or ""),
                ("Experience", job.get("experience") or ""),
            ],
            body,
        ),
        posted_at=(job.get("published_on") or None),
    )
