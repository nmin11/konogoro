from konogoro_collector.adapters.changes import FileChangeLog
from konogoro_collector.core.changes import change_events, field_changes
from konogoro_collector.core.models import Change

BEFORE = {
    "salary_min": 500,
    "salary_max": 800,
    "salary_monthly_min": "unknown",
    "salary_monthly_max": "unknown",
    "japanese_level": "business",
    "jlpt_min": "unknown",
    "japanese_source_text": ["日本語ビジネスレベル必須。"],
    "remote": "partial",
}


def test_follows_pay_and_nothing_else():
    after = BEFORE | {"salary_max": 900, "remote": "full"}

    assert field_changes("hrmos-acme-1", BEFORE, after, "2026-12-09") == [
        Change("hrmos-acme-1", "2026-12-09", "salary_max", 800, 900)
    ]


def test_japanese_level_counts_only_when_its_sentences_changed():
    wavered = BEFORE | {"japanese_level": "fluent"}
    rewritten = wavered | {"jlpt_min": "N1", "japanese_source_text": ["日本語能力試験N1必須。"]}

    assert field_changes("j", BEFORE, wavered, "2026-12-09") == []
    assert [change.field for change in field_changes("j", BEFORE, rewritten, "2026-12-09")] == [
        "japanese_level",
        "jlpt_min",
    ]


def test_events_show_the_whole_range_at_each_step():
    # 500~800 → 500~900 → 600~900, and the posting now says 600~900.
    now = BEFORE | {"salary_min": 600, "salary_max": 900}
    changes = [
        Change("j", "2026-12-09", "salary_max", 800, 900),
        Change("j", "2026-12-16", "salary_min", 500, 600),
    ]

    first, second = change_events(now, changes)

    assert (first["date"], first["kind"]) == ("2026-12-09", "salary")
    assert (first["before"]["salary_min"], first["before"]["salary_max"]) == (500, 800)
    assert (first["after"]["salary_min"], first["after"]["salary_max"]) == (500, 900)
    assert (second["before"]["salary_min"], second["after"]["salary_min"]) == (500, 600)
    assert second["after"]["salary_max"] == 900


def test_the_record_keeps_numbers_as_numbers(tmp_path):
    log = FileChangeLog(tmp_path)
    assert log.read() == {}

    log.add([Change("j", "2026-12-09", "salary_max", 800, "unknown")])
    log.add([Change("j", "2026-12-16", "salary_monthly_min", 22.5, 25)])
    log.add([Change("k", "2026-12-16", "jlpt_min", "N2", "N1")])

    assert log.read() == {
        "j": [
            Change("j", "2026-12-09", "salary_max", 800, "unknown"),
            Change("j", "2026-12-16", "salary_monthly_min", 22.5, 25),
        ],
        "k": [Change("k", "2026-12-16", "jlpt_min", "N2", "N1")],
    }
    assert (tmp_path / "changes.csv").read_text(encoding="utf-8").splitlines()[:2] == [
        "job_id,date,field,old,new",
        "j,2026-12-09,salary_max,800,unknown",
    ]
