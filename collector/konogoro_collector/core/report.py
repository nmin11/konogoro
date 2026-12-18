"""Weekly reports, counted from the published list.

A week runs Monday to Sunday in Japan, and only finished weeks are reported.
Every run counts every week again,
so a posting extracted late still lands in the week it was posted.

A week also names the articles developers read most:
those that appeared in it, ranked by bookmarks, one per site.
Only the title, its translation when there is one, and the link are published, never the count.

Its notable lines are the pay changes recorded in it, how the roles and the Japanese asked for
differ from the week before, and the companies that posted several at once.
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

# A share of fewer new postings than this moves by chance, so the week's shares are left out,
# and so are roles whose share moved by fewer points than this.
ENOUGH_FOR_SHARES = 30
ROLE_SHIFT = 5
ROLE_SHIFTS = 2

# The ends of a pay range, the one that tells a raise from a cut first.
PAY_ENDS = ("salary_max", "salary_min", "salary_monthly_max", "salary_monthly_min")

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


def percent(part: int, whole: int) -> int:
    return round(100 * part / whole)


def pay_direction(event: Mapping[str, Any]) -> str | None:
    """Whether a pay change raised or lowered the range, read from the first end both sides state."""
    for end in PAY_ENDS:
        before, after = event["before"][end], event["after"][end]
        if "unknown" not in (before, after) and before != after:
            return "raised" if after > before else "lowered"
    return None


def pay_changes(
    events: Mapping[str, Iterable[Mapping[str, Any]]], first: str, last: str
) -> list[dict[str, Any]]:
    """One line counting the postings whose pay changed from first to last.
    A posting that only began or stopped stating its pay is counted but is neither raised nor cut."""
    directions = [
        pay_direction(event)
        for job_events in events.values()
        for event in job_events
        if event["kind"] == "salary" and first <= event["date"] <= last
    ]
    if not directions:
        return []
    return [
        {
            "kind": "salary_changed",
            "count": len(directions),
            "raised": directions.count("raised"),
            "lowered": directions.count("lowered"),
        }
    ]


def asks_business_japanese(summary: Mapping[str, Any]) -> bool:
    return summary["language_either"] != "yes" and summary["japanese_level"] in (
        "business",
        "fluent",
    )


def needs_no_japanese(summary: Mapping[str, Any]) -> bool:
    return summary["language_either"] == "yes" or summary["japanese_level"] == "none"


def share_changes(
    new: list[Mapping[str, Any]], before: list[Mapping[str, Any]]
) -> list[dict[str, Any]]:
    """How the week's new postings differ from the week before:
    the roles whose share moved most, and the Japanese they ask for.
    Left out when either week is too small for its shares to mean anything."""
    if min(len(new), len(before)) < ENOUGH_FOR_SHARES:
        return []
    roles, roles_before = Counter(s["role"] for s in new), Counter(s["role"] for s in before)
    shifts = [
        {
            "kind": "role_share",
            "role": role,
            "share": percent(roles[role], len(new)),
            "previous": percent(roles_before[role], len(before)),
        }
        for role in sorted(roles | roles_before)
    ]
    shifts = [shift for shift in shifts if abs(shift["share"] - shift["previous"]) >= ROLE_SHIFT]
    shifts.sort(key=lambda shift: (-abs(shift["share"] - shift["previous"]), shift["role"]))
    japanese = {
        "kind": "japanese",
        "business": percent(sum(map(asks_business_japanese, new)), len(new)),
        "business_previous": percent(sum(map(asks_business_japanese, before)), len(before)),
        "not_needed": sum(map(needs_no_japanese, new)),
        "not_needed_previous": sum(map(needs_no_japanese, before)),
    }
    return [*shifts[:ROLE_SHIFTS], japanese]


def weekly_report(
    index: Iterable[Mapping[str, Any]],
    start: date,
    articles: Iterable[Mapping[str, Any]] = (),
    excluded_sites: Collection[str] = (),
    events: Mapping[str, Iterable[Mapping[str, Any]]] | None = None,
) -> dict[str, Any]:
    """events are the recorded changes of the published postings by job id."""
    first, last = start.isoformat(), (start + WEEK - timedelta(days=1)).isoformat()
    week_before = (start - WEEK).isoformat()
    index = list(index)
    new = [s for s in index if first <= (new_on(s) or "") <= last]
    before = [s for s in index if week_before <= (new_on(s) or "") < first]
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
            *pay_changes(events or {}, first, last),
            *share_changes(new, before),
            *(
                    {"kind": "posted_together", "company": company, "count": count}
                for company, count in sorted(
                    together.items(), key=lambda item: (-item[1], item[0])
                )
                if count >= (POSTED_TOGETHER if company in listed else POSTED_TOGETHER_UNLISTED)
            ),
        ],
        "articles": top_articles(articles, first, last, excluded_sites),
    }


def weekly_reports(
    index: list[Mapping[str, Any]],
    today: date,
    articles: Collection[Mapping[str, Any]] = (),
    excluded_sites: Collection[str] = (),
    events: Mapping[str, Iterable[Mapping[str, Any]]] | None = None,
) -> list[dict[str, Any]]:
    """One report per finished week, oldest first."""
    start = first_week(index)
    reports = []
    while start is not None and start + WEEK <= today:
        reports.append(weekly_report(index, start, articles, excluded_sites, events))
        start += WEEK
    return reports
