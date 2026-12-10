"""Lever job sites, read through the public postings API
(api.lever.co/v0/postings/<site>?mode=json).

One request returns every posting of the site with its body,
so listing keeps the postings and fetching reads them back.

Target options (targets.toml):
    site          the path segment of jobs.lever.co/<site>
    title_filter  name of a TITLE_FILTERS entry; only matching titles are collected
    locations     only postings whose location contains one of these;
                  for sites that cover more countries than Japan.
                  The API's country code is not used: postings written in Japanese lack it
"""

import json
from datetime import datetime, timezone

from ..core.models import Posting, PostingRef, Target
from ..core.ports import Fetcher, SourceError
from .common import (
    JAPAN,
    check_title_filter,
    html_to_text,
    sections,
    title_filter_patterns,
    title_matches,
)

NAME = "lever"
API_URL = "https://api.lever.co/v0/postings"


class LeverSource:
    name = NAME

    def __init__(self, fetcher: Fetcher):
        self._fetcher = fetcher
        self._postings: dict[str, Posting] = {}

    def scope(self, target: Target) -> str:
        options = target.options
        return json.dumps(
            [
                options["site"],
                sorted(options.get("locations") or []),
                title_filter_patterns(options.get("title_filter")),
            ],
            ensure_ascii=False,
        )

    def list_postings(self, target: Target) -> list[PostingRef]:
        site = target.options["site"]
        title_filter = target.options.get("title_filter")
        locations = target.options.get("locations") or []
        check_title_filter(title_filter, site)

        refs = []
        for job in parse_jobs(self._fetcher.get(f"{API_URL}/{site}?mode=json")):
            if title_filter and not title_matches(title_filter, job["text"]):
                continue
            if locations and not any(place in where for place in locations for where in places(job)):
                continue
            ref = PostingRef(source_id=f"{site}-{job['id']}", url=job["hostedUrl"])
            self._postings[ref.source_id] = to_posting(job)
            refs.append(ref)
        return refs

    def fetch_posting(self, ref: PostingRef) -> Posting:
        try:
            return self._postings[ref.source_id]
        except KeyError:
            raise SourceError(f"not on the site's list: {ref.url}") from None


def parse_jobs(body: str) -> list[dict]:
    try:
        jobs = json.loads(body)
        for job in jobs:
            job["id"], job["text"], job["hostedUrl"]
    except (ValueError, KeyError, TypeError) as error:
        raise SourceError(f"not a Lever posting list: {error!r}") from error
    return jobs


def places(job: dict) -> list[str]:
    categories = job.get("categories") or {}
    names = [categories.get("location"), *(categories.get("allLocations") or [])]
    return list(dict.fromkeys(name.strip() for name in names if name and name.strip()))


def to_posting(job: dict) -> Posting:
    """A Lever posting is an opening text, titled lists and a closing text."""
    parts = [html_to_text(job.get("description") or "")]
    for block in job.get("lists") or []:
        items = html_to_text(f"<ul>{block.get('content') or ''}</ul>")
        parts.append(f"## {' '.join((block.get('text') or '').split())}\n\n{items}")
    parts.append(html_to_text(job.get("additional") or ""))
    body = "\n\n".join(part for part in parts if part.strip())
    if not body:
        raise SourceError(f"posting without a body: {job['hostedUrl']}")

    categories = job.get("categories") or {}
    team = [categories.get("department"), categories.get("team")]
    title = " ".join(job["text"].split())
    return Posting(
        title=title,
        text=sections(
            title,
            [
                ("Location", " / ".join(places(job))),
                ("Team", " / ".join(dict.fromkeys(name for name in team if name))),
                ("Commitment", categories.get("commitment") or ""),
                ("Workplace", job.get("workplaceType") or ""),
                ("Salary", _salary(job)),
            ],
            body,
        ),
        posted_at=_posted_at(job.get("createdAt")),
    )


def _salary(job: dict) -> str:
    lines = []
    if pay := job.get("salaryRange"):
        amounts = " - ".join(str(pay[key]) for key in ("min", "max") if pay.get(key) is not None)
        lines.append(" ".join(part for part in [amounts, pay.get("currency"), pay.get("interval")] if part))
    if note := job.get("salaryDescription"):
        lines.append(html_to_text(note))
    return "\n\n".join(line for line in lines if line)


def _posted_at(created_ms) -> str | None:
    if not isinstance(created_ms, (int, float)):
        return None
    return datetime.fromtimestamp(created_ms / 1000, timezone.utc).astimezone(JAPAN).date().isoformat()
