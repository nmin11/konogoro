"""Monthly reports, counted from the published list.

A month is a calendar month in Japan, and only finished months are reported,
starting with the first month the collector watched from its first day.
Every run counts every month again, like the weekly reports.

A month also names a few widely read articles: the most bookmarked are offered as candidates
when the text is drafted, and the person checking it keeps the ones worth naming.

Postings that went up in the month show where hiring is heading;
postings open at its end show what a reader can apply to.
The two are kept apart: many postings stay open for years.
"""

from collections import Counter
from collections.abc import Collection, Iterable, Mapping, Sequence
from datetime import date, timedelta
from typing import Any

from .report import named_article, new_on, top_articles

# The roles counted on their own, in the order the report shows them.
# Game roles go together, as in the list filter.
# The rest (open positions, the few of a kind and what fits no role) are counted together as "other".
ROLE_GROUPS: dict[str, tuple[str, ...]] = {
    "backend": ("backend",),
    "frontend": ("frontend",),
    "fullstack": ("fullstack",),
    "mobile": ("mobile",),
    "infra": ("infra",),
    "security": ("security",),
    "data": ("data",),
    "ai": ("ai",),
    "embedded": ("embedded",),
    "game": ("game_client", "game_server", "game_other"),
    "qa": ("qa",),
    "corporate_it": ("corporate_it",),
    "erp": ("erp",),
    "fde": ("fde",),
    "pm": ("pm",),
    "manager": ("manager",),
}
OTHER = "other"
COMPANY_PAGES = "company_pages"

# The month's most read articles are offered to the person who checks the text,
# who keeps the few that show where the industry's attention was.
ARTICLE_CANDIDATES = 10

TOP_TECHS = 6
TOP_COMPANIES = 8
EXPERIENCE = ("none", "1-2", "3-4", "5+")
ENGAGEMENT = ("in_house", "contracted", "onsite", "unknown")
LANGUAGE = ("no_japanese", "either", "conversational", "business", "unstated_en", "unstated_ja")


def role_group(summary: Mapping[str, Any]) -> str:
    for group, roles in ROLE_GROUPS.items():
        if summary["role"] in roles:
            return group
    return OTHER


def language_need(summary: Mapping[str, Any]) -> str:
    """What a reader must speak to apply.
    A posting that states no level still asks for the language it is written in."""
    japanese = summary["japanese_level"]
    if japanese == "none":
        return "no_japanese"
    if summary["language_either"] == "yes":
        return "either"
    if japanese == "conversational":
        return "conversational"
    if japanese in ("business", "fluent"):
        return "business"
    return f"unstated_{summary['language']}"


def experience_band(summary: Mapping[str, Any]) -> str | None:
    years = summary["experience_years_min"]
    if not _is_number(years):
        return None
    return "none" if years == 0 else "1-2" if years < 3 else "3-4" if years < 5 else "5+"


def techs(summary: Mapping[str, Any]) -> set[str]:
    """Required technologies, counting each either-or group's members too, as the list filter does."""
    return {*summary["stack_required"], *(tech for group in summary["stack_any_of"] for tech in group)}


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _median(values: Sequence[float]) -> float | None:
    if not values:
        return None
    ordered, middle = sorted(values), len(values) // 2
    return ordered[middle] if len(ordered) % 2 else (ordered[middle - 1] + ordered[middle]) / 2


def _salary(postings: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Yearly pay in ten thousands of yen, of the postings that state it."""
    stated = [s for s in postings if _is_number(s["salary_min"])]
    return {
        "count": len(postings),
        "stated": len(stated),
        "min_median": _median([s["salary_min"] for s in stated]),
        "max_median": _median([s["salary_max"] for s in stated if _is_number(s["salary_max"])]),
    }


def _next_month(first: date) -> date:
    return (first.replace(day=28) + timedelta(days=4)).replace(day=1)


def _previous_month(first: date) -> date:
    return (first - timedelta(days=1)).replace(day=1)


def _new_in(index: Iterable[Mapping[str, Any]], first: date) -> list[Mapping[str, Any]]:
    month = first.isoformat()[:7]
    return [s for s in index if (new_on(s) or "").startswith(month)]


def _pairs(keys: Iterable[str], now: Counter[str], before: Counter[str]) -> list[dict[str, Any]]:
    return [{"key": key, "count": now[key], "previous": before[key]} for key in keys]


def monthly_report(
    index: Iterable[Mapping[str, Any]],
    first: date,
    boards: Collection[str] = (),
    watched_from: str | None = None,
) -> dict[str, Any]:
    """first is the first day of the month.
    watched_from is the day the collector began: a previous month that started earlier
    misses the postings taken down before then, and is marked as partly counted."""
    index = list(index)
    end = (_next_month(first) - timedelta(days=1)).isoformat()
    before = _previous_month(first)
    new, previous = _new_in(index, first), _new_in(index, before)
    opened = [
        s for s in index if s["first_seen_at"] <= end and (s["closed_at"] or "9999") > end
    ]

    roles, previous_roles = Counter(map(role_group, new)), Counter(map(role_group, previous))
    stacks = {}
    for group in ROLE_GROUPS:
        of_group = [s for s in new if role_group(s) == group]
        of_group_before = [s for s in previous if role_group(s) == group]
        now = Counter(tech for s in of_group for tech in techs(s))
        then = Counter(tech for s in of_group_before for tech in techs(s))
        top = sorted(now.items(), key=lambda item: (-item[1], item[0]))[:TOP_TECHS]
        stacks[group] = {
            "count": len(of_group),
            "previous_count": len(of_group_before),
            "techs": [{"name": name, "count": count, "previous": then[name]} for name, count in top],
        }

    bands = Counter(filter(None, map(experience_band, new)))
    previous_bands = Counter(filter(None, map(experience_band, previous)))
    english = Counter(s["english_level"] for s in opened)
    overseas = Counter(s["overseas_application"] for s in opened)
    visa = Counter(s["visa_support"] for s in opened)

    by_company: dict[str, list[Mapping[str, Any]]] = {}
    for s in new:
        by_company.setdefault(s["company"], []).append(s)
    busiest = sorted(by_company.items(), key=lambda item: (-len(item[1]), item[0]))[:TOP_COMPANIES]

    def source_of(s: Mapping[str, Any]) -> str:
        return s["source"] if s["source"] in boards else COMPANY_PAGES

    new_by_source, open_by_source = Counter(map(source_of, new)), Counter(map(source_of, opened))

    return {
        "month": first.isoformat()[:7],
        "start": first.isoformat(),
        "end": end,
        "previous_month": before.isoformat()[:7],
        "previous_partial": watched_from is not None and before.isoformat() < watched_from,
        "new_count": len(new),
        "previous_new_count": len(previous),
        "open_count": len(opened),
        "roles": _pairs([*ROLE_GROUPS, OTHER], roles, previous_roles),
        "stacks": stacks,
        "language": {
            "needs": [{"key": key, "count": count} for key, count in
                      ((key, sum(language_need(s) == key for s in opened)) for key in LANGUAGE)],
            "english_business": english["business"],
            "english_stated": len(opened) - english["unknown"],
            "overseas_yes": overseas["yes"],
            "overseas_stated": len(opened) - overseas["unknown"],
            "visa_yes": visa["yes"] + visa["conditional"],
            "visa_stated": len(opened) - visa["unknown"],
        },
        "experience": {
            "stated": sum(bands.values()),
            "previous_stated": sum(previous_bands.values()),
            "bands": _pairs(EXPERIENCE, bands, previous_bands),
        },
        "salary": {
            "all": _salary(new),
            "roles": [
                {"key": group, **_salary([s for s in new if role_group(s) == group])}
                for group in ROLE_GROUPS
            ],
        },
        "engagement": _pairs(
            ENGAGEMENT,
            Counter(s.get("engagement") or "unknown" for s in new),
            Counter(s.get("engagement") or "unknown" for s in previous),
        ),
        "companies": [
            {
                "company": company,
                "count": len(postings),
                "roles": [role for role, _ in Counter(s["role"] for s in postings).most_common(2)],
                "engagement": Counter(
                    s.get("engagement") or "unknown" for s in postings
                ).most_common(1)[0][0],
            }
            for company, postings in busiest
        ],
        "sources": [
            {
                "source": source,
                "new": new_by_source[source],
                "open": count,
                "companies": len({s["company"] for s in opened if source_of(s) == source}),
                "facts_only": all(
                    s["disclosure"] == "facts" for s in opened if source_of(s) == source
                ),
            }
            for source, count in sorted(open_by_source.items(), key=lambda item: (-item[1], item[0]))
        ],
    }


def article_candidates(
    articles: Iterable[Mapping[str, Any]], first: date, excluded_sites: Collection[str] = ()
) -> list[dict[str, str]]:
    """The most read articles that appeared in the month starting on first, one per site."""
    last = _next_month(first) - timedelta(days=1)
    return top_articles(
        articles, first.isoformat(), last.isoformat(), excluded_sites, ARTICLE_CANDIDATES
    )


def picked_articles(
    picks: Iterable[Mapping[str, Any]], articles: Iterable[Mapping[str, Any]]
) -> list[dict[str, str]]:
    """The articles a month's text names, in its order, as the report publishes them.
    One no longer on record is left out."""
    by_url = {article["url"]: article for article in articles}
    return [named_article(by_url[pick["url"]]) for pick in picks if pick.get("url") in by_url]


def monthly_reports(
    index: list[Mapping[str, Any]], today: date, boards: Collection[str] = ()
) -> list[dict[str, Any]]:
    """One report per finished month, oldest first."""
    seen = [summary["first_seen_at"] for summary in index]
    if not seen:
        return []
    watched_from = min(seen)
    began = date.fromisoformat(watched_from)
    first = began if began.day == 1 else _next_month(began)
    reports = []
    while _next_month(first) <= today:
        reports.append(monthly_report(index, first, boards, watched_from))
        first = _next_month(first)
    return reports
