"""Weekly reports, counted from the published list.

A week runs Monday to Sunday in Japan, and only finished weeks are reported.
Every run counts every week again,
so a posting extracted late still lands in the week it was posted.

A week also names the articles developers read most:
those that appeared in it, ranked by bookmarks, one per site.
Only the title, its translation when there is one, and the link are published, never the count.
"""

from collections import Counter
from collections.abc import Collection, Iterable, Mapping
from datetime import date, timedelta
from typing import Any

# This many postings from one company in one week are worth a line.
# A company on the company list is one readers know, so fewer are enough;
# an employer known only from a job board needs many more.
POSTED_TOGETHER = 3
POSTED_TOGETHER_UNLISTED = 10

TOP_ARTICLES = 3

WEEK = timedelta(days=7)


def named_article(article: Mapping[str, Any]) -> dict[str, str]:
    """What a report publishes of an article: no count, and the Korean title once there is one."""
    named = {"url": article["url"], "title": article["title"], "site": article["site"]}
    if article.get("title_ko"):
        named["title_ko"] = article["title_ko"]
    return named


def top_articles(
    articles: Iterable[Mapping[str, Any]],
    first: str,
    last: str,
    excluded_sites: Collection[str] = (),
    limit: int = TOP_ARTICLES,
) -> list[dict[str, str]]:
    """The most bookmarked articles that appeared from first to last, most first.
    A site gets one place, so one busy blog does not fill the list.
    An excluded site and every host under it is passed over: news outlets, mostly."""
    picked: dict[str, dict[str, str]] = {}
    ranked = sorted(
        (article for article in articles if first <= article["posted_at"] <= last),
        key=lambda article: (-article["bookmarks"], article["url"]),
    )
    for article in ranked:
        site = article["site"]
        if site in picked or any(
            site == excluded or site.endswith(f".{excluded}") for excluded in excluded_sites
        ):
            continue
        picked[site] = named_article(article)
        if len(picked) == limit:
            break
    return list(picked.values())


def new_on(summary: Mapping[str, Any]) -> str | None:
    """The day a posting went up: its posted date, else the day it was first seen.
    A baseline posting was open before it was first seen, so that day says nothing."""
    if summary["posted_at"] != "unknown":
        return summary["posted_at"]
    return None if summary["baseline"] else summary["first_seen_at"]


def first_week(index: Iterable[Mapping[str, Any]]) -> date | None:
    """The Monday of the first week the collector watched from start to end.
    Closures before that went unseen."""
    seen = [summary["first_seen_at"] for summary in index]
    if not seen:
        return None
    began = date.fromisoformat(min(seen))
    return began + timedelta(days=-began.weekday() % 7)


def weekly_report(
    index: Iterable[Mapping[str, Any]],
    start: date,
    articles: Iterable[Mapping[str, Any]] = (),
    excluded_sites: Collection[str] = (),
) -> dict[str, Any]:
    first, last = start.isoformat(), (start + WEEK - timedelta(days=1)).isoformat()
    index = list(index)
    new = [s for s in index if first <= (new_on(s) or "") <= last]
    closed = [s for s in index if first <= (s["closed_at"] or "") <= last]
    together = Counter(s["company"] for s in new)
    listed = {s["company"] for s in new if s["company_category"]}
    return {
        "start": first,
        "end": last,
        # Newest first.
        "new_job_ids": [
            s["job_id"] for s in sorted(new, key=lambda s: (new_on(s), s["job_id"]), reverse=True)
        ],
        "closed_job_ids": sorted(s["job_id"] for s in closed),
        "notable": [
            {"kind": "posted_together", "company": company, "count": count}
            for company, count in sorted(together.items(), key=lambda item: (-item[1], item[0]))
            if count >= (POSTED_TOGETHER if company in listed else POSTED_TOGETHER_UNLISTED)
        ],
        "articles": top_articles(articles, first, last, excluded_sites),
    }


def weekly_reports(
    index: list[Mapping[str, Any]],
    today: date,
    articles: Collection[Mapping[str, Any]] = (),
    excluded_sites: Collection[str] = (),
) -> list[dict[str, Any]]:
    """One report per finished week, oldest first."""
    start = first_week(index)
    reports = []
    while start is not None and start + WEEK <= today:
        reports.append(weekly_report(index, start, articles, excluded_sites))
        start += WEEK
    return reports
