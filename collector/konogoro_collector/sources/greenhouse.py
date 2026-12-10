"""Greenhouse job boards, read through the public job board API
(boards-api.greenhouse.io/v1/boards/<board>/jobs?content=true).

One request returns every posting of the board with its body,
so listing keeps the postings and fetching reads them back.

Target options (targets.toml):
    board         board token, the path segment of job-boards.greenhouse.io/<board>
    title_filter  name of a TITLE_FILTERS entry; only matching titles are collected
    locations     only postings whose location or office contains one of these;
                  for boards that cover more countries than Japan
"""

import html
import json

from ..core.models import Posting, PostingRef, Target
from ..core.ports import Fetcher, SourceError
from .common import (
    check_title_filter,
    html_to_text,
    japan_date,
    sections,
    title_filter_patterns,
    title_matches,
)

NAME = "greenhouse"
API_URL = "https://boards-api.greenhouse.io/v1/boards"


class GreenhouseSource:
    name = NAME

    def __init__(self, fetcher: Fetcher):
        self._fetcher = fetcher
        self._postings: dict[str, Posting] = {}

    def scope(self, target: Target) -> str:
        options = target.options
        return json.dumps(
            [
                options["board"],
                sorted(options.get("locations") or []),
                title_filter_patterns(options.get("title_filter")),
            ],
            ensure_ascii=False,
        )

    def list_postings(self, target: Target) -> list[PostingRef]:
        board = target.options["board"]
        title_filter = target.options.get("title_filter")
        locations = target.options.get("locations") or []
        check_title_filter(title_filter, board)

        refs = []
        for job in parse_jobs(self._fetcher.get(f"{API_URL}/{board}/jobs?content=true")):
            if title_filter and not title_matches(title_filter, job["title"]):
                continue
            if locations and not any(place in where for place in locations for where in places(job)):
                continue
            ref = PostingRef(source_id=f"{board}-{job['id']}", url=job["absolute_url"])
            self._postings[ref.source_id] = to_posting(job)
            refs.append(ref)
        return refs

    def fetch_posting(self, ref: PostingRef) -> Posting:
        try:
            return self._postings[ref.source_id]
        except KeyError:
            raise SourceError(f"not on the board's list: {ref.url}") from None


def parse_jobs(body: str) -> list[dict]:
    try:
        jobs = json.loads(body)["jobs"]
        for job in jobs:
            job["id"], job["title"], job["absolute_url"]
    except (ValueError, KeyError, TypeError) as error:
        raise SourceError(f"not a Greenhouse job list: {error!r}") from error
    return jobs


def places(job: dict) -> list[str]:
    """Where the posting says the work is: its location and its offices."""
    names = [(job.get("location") or {}).get("name")]
    for office in job.get("offices") or []:
        names += [office.get("name"), office.get("location")]
    return list(dict.fromkeys(name.strip() for name in names if name and name.strip()))


def to_posting(job: dict) -> Posting:
    # The API gives the body as HTML with its markup escaped.
    body = html_to_text(html.unescape(job.get("content") or ""))
    if not body:
        raise SourceError(f"posting without a body: {job['absolute_url']}")
    departments = [d["name"] for d in job.get("departments") or [] if d.get("name")]
    title = " ".join(job["title"].split())
    published = job.get("first_published")
    return Posting(
        title=title,
        text=sections(
            title,
            [("Location", " / ".join(places(job))), ("Department", " / ".join(departments))],
            body,
        ),
        posted_at=japan_date(published) if published else None,
    )
