from datetime import date

from konogoro_collector.core.report import weekly_reports


def summary(job_id, company="Acme", posted_at="unknown", first_seen_at="2026-11-29", **fields):
    return {
        "job_id": job_id,
        "company": company,
        "company_category": "게임",
        "posted_at": posted_at,
        "first_seen_at": first_seen_at,
        "baseline": False,
        "closed_at": None,
        **fields,
    }


def test_counts_a_week_from_monday_to_sunday():
    index = [
        summary("old", posted_at="2025-06-11", baseline=True),
        summary("sunday-before", posted_at="2026-11-29"),
        summary("monday", posted_at="2026-11-30"),
        summary("sunday", posted_at="2026-12-06"),
        summary("next-monday", posted_at="2026-12-07"),
        summary("closed", posted_at="2025-01-01", closed_at="2026-12-03"),
    ]

    (report,) = weekly_reports(index, today=date(2026, 12, 9))

    assert (report["start"], report["end"]) == ("2026-11-30", "2026-12-06")
    assert report["new_job_ids"] == ["sunday", "monday"]
    assert report["closed_job_ids"] == ["closed"]
    assert report["notable"] == []


def test_a_week_is_reported_once_it_has_ended():
    index = [summary("a")]
    assert weekly_reports(index, today=date(2026, 12, 6)) == []
    assert len(weekly_reports(index, today=date(2026, 12, 7))) == 1
    assert len(weekly_reports(index, today=date(2026, 12, 14))) == 2


def test_a_posting_without_a_posted_date_is_new_when_first_seen():
    index = [
        summary("old", posted_at="2025-06-11"),
        summary("seen", first_seen_at="2026-12-02"),
        # Already open when a wider scope first caught it.
        summary("baseline", first_seen_at="2026-12-02", baseline=True),
    ]

    (report,) = weekly_reports(index, today=date(2026, 12, 9))

    assert report["new_job_ids"] == ["seen"]


def test_notes_a_company_that_posts_several_at_once():
    index = [
        *(summary(f"acme-{n}", posted_at="2026-12-02") for n in range(3)),
        *(summary(f"other-{n}", company="Other", posted_at="2026-12-02") for n in range(2)),
    ]

    (report,) = weekly_reports(index, today=date(2026, 12, 9))

    assert report["notable"] == [{"kind": "posted_together", "company": "Acme", "count": 3}]


def test_an_employer_off_the_company_list_needs_ten_postings_to_be_noted():
    def board(company, count):
        return [
            summary(f"{company}-{n}", company=company, company_category="", posted_at="2026-12-02")
            for n in range(count)
        ]

    (report,) = weekly_reports([*board("Nine", 9), *board("Ten", 10)], today=date(2026, 12, 9))

    assert report["notable"] == [{"kind": "posted_together", "company": "Ten", "count": 10}]


def test_names_the_most_read_articles_of_the_week_one_per_site():
    def article(url, bookmarks, posted_at="2026-12-02"):
        site = url.split("/")[2].removeprefix("www.")
        return {"url": url, "site": site, "title": f"title of {url}", "posted_at": posted_at, "bookmarks": bookmarks}

    articles = [
        article("https://zenn.dev/a/articles/1", 300),
        article("https://zenn.dev/b/articles/2", 250),
        article("https://www.itmedia.co.jp/news/articles/1.html", 900),
        article("https://atmarkit.itmedia.co.jp/ait/articles/2.html", 800),
        article("https://tech.example.co.jp/entry/3", 120),
        article("https://blog.example.dev/4", 80),
        article("https://qiita.com/c/items/5", 60),
        article("https://next.example/6", 999, posted_at="2026-12-07"),
    ]

    (report,) = weekly_reports(
        [summary("a")], today=date(2026, 12, 9), articles=articles, excluded_sites={"itmedia.co.jp"}
    )

    assert report["articles"] == [
        {"url": "https://zenn.dev/a/articles/1", "title": "title of https://zenn.dev/a/articles/1", "site": "zenn.dev"},
        {"url": "https://tech.example.co.jp/entry/3", "title": "title of https://tech.example.co.jp/entry/3", "site": "tech.example.co.jp"},
        {"url": "https://blog.example.dev/4", "title": "title of https://blog.example.dev/4", "site": "blog.example.dev"},
    ]


def test_notes_pay_changes_and_how_the_new_postings_differ_from_the_week_before():
    def posted(week, role, count, **fields):
        return [
            summary(
                f"{week}-{role}-{n}",
                company=f"{week}-{role}-{n}",
                posted_at="2026-11-25" if week == "before" else "2026-12-02",
                role=role,
                **{"japanese_level": "unknown", "language_either": "no", **fields},
            )
            for n in range(count)
        ]

    index = [
        *posted("before", "backend", 20),
        *posted("before", "infra", 20, japanese_level="business"),
        *posted("now", "backend", 30, japanese_level="fluent"),
        *posted("now", "infra", 8),
        *posted("now", "data", 2, japanese_level="none"),
    ]
    unknown = {"salary_monthly_max": "unknown", "salary_monthly_min": "unknown"}
    events = {
        "now-backend-0": [
            {
                "date": "2026-12-03",
                "kind": "salary",
                "before": {"salary_max": 1000, "salary_min": 600, **unknown},
                "after": {"salary_max": 1200, "salary_min": 600, **unknown},
            },
            {"date": "2026-12-03", "kind": "japanese", "before": {}, "after": {}},
        ],
        "now-infra-0": [
            {
                "date": "2026-12-04",
                "kind": "salary",
                "before": {"salary_max": "unknown", "salary_min": 500, **unknown},
                "after": {"salary_max": "unknown", "salary_min": 450, **unknown},
            },
            # The week after: not this report's.
            {
                "date": "2026-12-08",
                "kind": "salary",
                "before": {"salary_max": "unknown", "salary_min": 450, **unknown},
                "after": {"salary_max": "unknown", "salary_min": 700, **unknown},
            },
        ],
    }

    report = weekly_reports(index, today=date(2026, 12, 9), events=events)[-1]

    assert report["start"] == "2026-11-30"
    assert report["notable"] == [
        {"kind": "salary_changed", "count": 2, "raised": 1, "lowered": 1},
        {"kind": "role_share", "role": "infra", "share": 20, "previous": 50},
        {"kind": "role_share", "role": "backend", "share": 75, "previous": 50},
        {
            "kind": "japanese",
            "business": 75,
            "business_previous": 50,
            "not_needed": 2,
            "not_needed_previous": 0,
        },
    ]
