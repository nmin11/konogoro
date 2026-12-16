"""Greenhouse, Lever and Workable give postings as JSON.
The bodies here are hand-written in the shape the APIs return;
real postings are never committed."""

import json

import pytest

from konogoro_collector.core.models import Target
from konogoro_collector.core.ports import SourceError
from konogoro_collector.sources.greenhouse import GreenhouseSource
from konogoro_collector.sources.lever import LeverSource
from konogoro_collector.sources.workable import WorkableSource


class Pages:
    def __init__(self, pages: dict[str, str]):
        self.pages = pages
        self.requested: list[str] = []

    def get(self, url: str) -> str:
        self.requested.append(url)
        return self.pages[url]


GREENHOUSE_URL = "https://boards-api.greenhouse.io/v1/boards/acme/jobs?content=true"
GREENHOUSE = {
    "jobs": [
        {
            "id": 11,
            "title": "Backend  Engineer",
            "absolute_url": "https://job-boards.greenhouse.io/acme/jobs/11",
            "location": {"name": "Hybrid"},
            "offices": [{"name": "Tokyo", "location": "Tokyo, Japan"}],
            "departments": [{"name": "Product Engineering"}],
            # Greenhouse escapes the markup of the body.
            "first_published": "2026-11-10T21:16:07-05:00",
            "content": "&lt;h2&gt;&lt;img src=&quot;x.png&quot;&gt;&lt;/h2&gt;"
            "&lt;h2&gt;業務内容&lt;/h2&gt;&lt;p&gt;APIの開発&lt;br&gt;運用&lt;/p&gt;"
            "&lt;ul&gt;&lt;li&gt;Go&lt;/li&gt;&lt;li&gt;年収 600万円 &amp;amp; 賞与&lt;/li&gt;&lt;/ul&gt;",
        },
        {
            "id": 12,
            "title": "Backend Engineer",
            "absolute_url": "https://job-boards.greenhouse.io/acme/jobs/12",
            "location": {"name": "Dublin"},
            "content": "&lt;p&gt;Elsewhere&lt;/p&gt;",
        },
        {
            "id": 13,
            "title": "Account Executive",
            "absolute_url": "https://job-boards.greenhouse.io/acme/jobs/13",
            "location": {"name": "Tokyo"},
            "content": "&lt;p&gt;Sales&lt;/p&gt;",
        },
    ]
}

LEVER_URL = "https://api.lever.co/v0/postings/acme?mode=json"
LEVER = [
    {
        "id": "aaa-111",
        "text": "Site Reliability Engineer",
        "hostedUrl": "https://jobs.lever.co/acme/aaa-111",
        "country": "JP",
        "categories": {
            "location": "Tokyo",
            "allLocations": ["Tokyo", "Susono, Shizuoka"],
            "department": "Platform",
            "team": "Cloud",
            "commitment": "Employee",
        },
        "workplaceType": "hybrid",
        # 2026-11-30 16:30 UTC is already December 1 in Japan.
        "createdAt": 1796056200000,
        "description": "<div><b>About Acme</b></div><div>We build tools.</div>",
        "lists": [
            {"text": "REQUIREMENTS", "content": "<li>5 years of Go</li><li>Business Japanese</li>"},
        ],
        "additional": "<div>Visa sponsorship is available.</div>",
        "salaryRange": {"min": 8000000, "max": 12000000, "currency": "JPY", "interval": "per-year-salary"},
    },
    {
        # Postings written in Japanese come without a country code.
        "id": "bbb-222",
        "text": "組み込みソフト開発",
        "hostedUrl": "https://jobs.lever.co/acme/bbb-222",
        "categories": {"location": "東京都中央区"},
        "createdAt": 1796056200000,
        "description": "<div>車載ソフトの開発</div>",
        "lists": [],
    },
    {
        "id": "ccc-333",
        "text": "Software Engineer",
        "hostedUrl": "https://jobs.lever.co/acme/ccc-333",
        "country": "US",
        "categories": {"location": "Palo Alto, CA"},
        "description": "<div>Elsewhere</div>",
    },
]

WORKABLE_URL = "https://apply.workable.com/api/v1/widget/accounts/acme?details=true"
WORKABLE = {
    "name": "Acme, inc.",
    "jobs": [
        {
            "title": "Software Engineer,  Backend - Acme",
            "shortcode": "AAA111",
            "url": "https://apply.workable.com/j/AAA111",
            "employment_type": "Full-time",
            "telecommuting": True,
            "department": "Mid-Career",
            "function": "Engineering",
            "experience": "Mid-Senior level",
            "published_on": "2026-11-12",
            "created_at": "2026-09-18",
            "country": "Japan",
            "city": "Minato City",
            "state": "Tokyo",
            "locations": [
                {"country": "Japan", "city": "Minato City", "region": "Tokyo", "hidden": False},
                {"country": "Japan", "city": "Fukuoka", "region": "Fukuoka", "hidden": False},
            ],
            "description": "<p><img src=\"x.png\"></p><h3>業務内容</h3><p>決済基盤の開発</p>"
            "<h3>応募資格</h3><ul><li>Goでの開発経験</li><li>日本語: ビジネスレベル</li></ul>",
        },
        {
            "title": "Software Engineer Internship - Acme",
            "shortcode": "BBB222",
            "url": "https://apply.workable.com/j/BBB222",
            "department": "New Graduates",
            "country": "Japan",
            "description": "<p>Summer internship</p>",
        },
        {
            "title": "Software Engineer",
            "shortcode": "CCC333",
            "url": "https://apply.workable.com/j/CCC333",
            "department": "Mid-Career",
            "country": "Vietnam",
            "description": "<p>Elsewhere</p>",
        },
        {
            "title": "Account Executive",
            "shortcode": "DDD444",
            "url": "https://apply.workable.com/j/DDD444",
            "department": "Mid-Career",
            "country": "Japan",
            "description": "<p>Sales</p>",
        },
    ],
}


def test_greenhouse_keeps_the_whole_body_of_engineering_postings_in_japan():
    pages = Pages({GREENHOUSE_URL: json.dumps(GREENHOUSE)})
    source = GreenhouseSource(pages)
    target = Target(
        "Acme",
        "greenhouse",
        {"board": "acme", "title_filter": "engineering", "locations": ["Japan", "Tokyo"]},
    )

    refs = source.list_postings(target)

    assert [(ref.source_id, ref.url) for ref in refs] == [
        ("acme-11", "https://job-boards.greenhouse.io/acme/jobs/11")
    ]
    posting = source.fetch_posting(refs[0])
    assert posting.title == "Backend Engineer"
    assert posting.posted_at == "2026-11-11"
    assert posting.text == (
        "# Backend Engineer\n\n"
        "## Location\n\nHybrid / Tokyo / Tokyo, Japan\n\n"
        "## Department\n\nProduct Engineering\n\n"
        "## 業務内容\n\nAPIの開発\n運用\n\n"
        "- Go\n- 年収 600万円 & 賞与\n"
    )
    assert pages.requested == [GREENHOUSE_URL]


def test_lever_joins_opening_lists_and_closing_text():
    source = LeverSource(Pages({LEVER_URL: json.dumps(LEVER)}))
    target = Target(
        "Acme",
        "lever",
        {"site": "acme", "title_filter": "engineering", "locations": ["Tokyo", "東京"]},
    )

    refs = source.list_postings(target)

    assert [ref.source_id for ref in refs] == ["acme-aaa-111", "acme-bbb-222"]
    posting = source.fetch_posting(refs[0])
    assert posting.posted_at == "2026-12-01"
    assert posting.text == (
        "# Site Reliability Engineer\n\n"
        "## Location\n\nTokyo / Susono, Shizuoka\n\n"
        "## Team\n\nPlatform / Cloud\n\n"
        "## Commitment\n\nEmployee\n\n"
        "## Workplace\n\nhybrid\n\n"
        "## Salary\n\n8000000 - 12000000 JPY per-year-salary\n\n"
        "About Acme\n\nWe build tools.\n\n"
        "## REQUIREMENTS\n\n- 5 years of Go\n- Business Japanese\n\n"
        "Visa sponsorship is available.\n"
    )
    assert source.fetch_posting(refs[1]).text == (
        "# 組み込みソフト開発\n\n## Location\n\n東京都中央区\n\n車載ソフトの開発\n"
    )


def test_workable_keeps_engineering_postings_in_japan_outside_skipped_departments():
    pages = Pages({WORKABLE_URL: json.dumps(WORKABLE)})
    source = WorkableSource(pages)
    target = Target(
        "Acme",
        "workable",
        {
            "account": "acme",
            "title_filter": "engineering",
            "countries": ["Japan"],
            "skip_departments": ["New Graduates"],
        },
    )

    refs = source.list_postings(target)

    assert [(ref.source_id, ref.url) for ref in refs] == [
        ("acme-aaa111", "https://apply.workable.com/j/AAA111")
    ]
    posting = source.fetch_posting(refs[0])
    assert posting.posted_at == "2026-11-12"
    assert posting.text == (
        "# Software Engineer, Backend - Acme\n\n"
        "## Location\n\nMinato City, Tokyo, Japan / Fukuoka, Fukuoka, Japan\n\n"
        "## Remote\n\nYes\n\n"
        "## Department\n\nMid-Career\n\n"
        "## Function\n\nEngineering\n\n"
        "## Employment type\n\nFull-time\n\n"
        "## Experience\n\nMid-Senior level\n\n"
        "### 業務内容\n\n決済基盤の開発\n\n"
        "### 応募資格\n\n- Goでの開発経験\n- 日本語: ビジネスレベル\n"
    )
    assert pages.requested == [WORKABLE_URL]


@pytest.mark.parametrize(
    ("source", "url", "option"),
    [
        (GreenhouseSource, GREENHOUSE_URL, "board"),
        (LeverSource, LEVER_URL, "site"),
        (WorkableSource, WORKABLE_URL, "account"),
    ],
)
def test_an_answer_that_is_not_a_posting_list_is_a_failure_not_an_empty_list(source, url, option):
    """An error page read as "no postings" would close every open posting of the company."""
    target = Target("Acme", source.name, {option: "acme"})
    for body in ("<html>Service unavailable</html>", json.dumps({"error": "not found"})):
        with pytest.raises(SourceError):
            source(Pages({url: body})).list_postings(target)


def test_a_scope_changes_with_the_filters():
    source = LeverSource(Pages({}))
    narrow = Target("Acme", "lever", {"site": "acme", "locations": ["Tokyo"]})
    wide = Target("Acme", "lever", {"site": "acme", "locations": ["Tokyo", "東京"]})
    assert source.scope(narrow) != source.scope(wide)
