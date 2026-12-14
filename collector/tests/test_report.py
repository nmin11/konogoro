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
