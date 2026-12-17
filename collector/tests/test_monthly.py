from datetime import date

from konogoro_collector.core.monthly import monthly_reports


def summary(job_id, posted_at="2026-12-05", **fields):
    return {
        "job_id": job_id,
        "company": "Acme",
        "company_category": "",
        "source": "hrmos",
        "disclosure": "full",
        "posted_at": posted_at,
        "first_seen_at": "2026-11-29",
        "baseline": False,
        "closed_at": None,
        "language": "ja",
        "role": "backend",
        "stack_required": [],
        "stack_any_of": [],
        "japanese_level": "unknown",
        "english_level": "unknown",
        "language_either": "no",
        "overseas_application": "unknown",
        "visa_support": "unknown",
        "experience_years_min": "unknown",
        "salary_min": "unknown",
        "salary_max": "unknown",
        "engagement": "in_house",
        **fields,
    }


def keyed(pairs):
    return {pair["key"]: pair for pair in pairs}


def test_reports_start_with_the_first_month_watched_from_its_first_day():
    index = [summary("a")]
    assert monthly_reports(index, today=date(2026, 12, 31)) == []
    (report,) = monthly_reports(index, today=date(2027, 1, 1))
    assert (report["month"], report["start"], report["end"]) == ("2026-12", "2026-12-01", "2026-12-31")
    assert (report["previous_month"], report["previous_partial"]) == ("2026-11", True)
    january = monthly_reports(index, today=date(2027, 2, 1))[1]
    assert (january["month"], january["previous_partial"]) == ("2027-01", False)


def test_counts_the_month_against_the_one_before():
    index = [
        summary("go-1", stack_required=["Go"], stack_any_of=[["AWS", "GCP"]], salary_min=600, salary_max=900),
        summary("go-2", stack_required=["Go", "AWS"], experience_years_min=3, salary_min=700, salary_max=1000),
        summary("game", role="game_server", engagement=None, experience_years_min=0),
        summary("any", role="open", engagement="onsite", company="Dispatch"),
        summary("before", posted_at="2026-11-20", stack_required=["Java"], experience_years_min=5),
        summary("next", posted_at="2027-01-02"),
    ]

    (report,) = monthly_reports(index, today=date(2027, 1, 5))

    assert (report["new_count"], report["previous_new_count"]) == (4, 1)
    roles = keyed(report["roles"])
    assert (roles["backend"]["count"], roles["backend"]["previous"]) == (2, 1)
    assert (roles["game"]["count"], roles["other"]["count"]) == (1, 1)
    backend = report["stacks"]["backend"]
    assert (backend["count"], backend["previous_count"]) == (2, 1)
    assert backend["techs"] == [
        {"name": "AWS", "count": 2, "previous": 0},
        {"name": "Go", "count": 2, "previous": 0},
        {"name": "GCP", "count": 1, "previous": 0},
    ]
    assert report["experience"]["stated"] == 2
    assert keyed(report["experience"]["bands"])["3-4"] == {"key": "3-4", "count": 1, "previous": 0}
    assert report["salary"]["all"] == {"count": 4, "stated": 2, "min_median": 650, "max_median": 950}
    engagement = keyed(report["engagement"])
    assert (engagement["in_house"]["count"], engagement["onsite"]["count"], engagement["unknown"]["count"]) == (2, 1, 1)
    assert report["companies"][0] == {
        "company": "Acme", "count": 3, "roles": ["backend", "game_server"], "engagement": "in_house"
    }


def test_language_and_sources_are_counted_over_what_was_open_when_the_month_ended():
    index = [
        summary("old", posted_at="2024-05-01", japanese_level="none", english_level="business"),
        summary("closed-in-month", posted_at="2024-05-01", closed_at="2026-12-20", japanese_level="none"),
        summary("closed-after", posted_at="2024-05-01", closed_at="2027-01-03", language="en"),
        summary("seen-after", first_seen_at="2027-01-02", posted_at="2027-01-02"),
        summary("board", source="green", disclosure="facts", company="Other", japanese_level="fluent",
                overseas_application="yes", visa_support="conditional"),
        summary("either", japanese_level="business", language_either="yes"),
    ]

    (report,) = monthly_reports(index, today=date(2027, 1, 5), boards={"green"})

    assert report["open_count"] == 4
    assert {need["key"]: need["count"] for need in report["language"]["needs"]} == {
        "no_japanese": 1, "either": 1, "conversational": 0, "business": 1, "unstated_en": 1, "unstated_ja": 0,
    }
    assert (report["language"]["english_business"], report["language"]["english_stated"]) == (1, 1)
    assert (report["language"]["overseas_yes"], report["language"]["visa_yes"]) == (1, 1)
    assert report["sources"] == [
        {"source": "company_pages", "new": 1, "open": 3, "companies": 1, "facts_only": False},
        {"source": "green", "new": 1, "open": 1, "companies": 1, "facts_only": True},
    ]
