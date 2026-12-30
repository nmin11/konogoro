import json
from dataclasses import replace
from datetime import date

from konogoro_collector.adapters.companies import read_companies
from konogoro_collector.adapters.files import FilePublishedStore
from konogoro_collector.core.monthly import ROLE_GROUPS
from konogoro_collector.core.models import Change, Company, RawPosting, Reopening
from konogoro_collector.core.publish import publish_jobs

RAW_TEXT = "日本語ビジネスレベル必須。\n社内の事情をここに書く。\n"
ACME = Company("Acme", "업무용 SaaS", False, "https://example.com/jobs", "partial", None)


def raw(
    source_id="acme-1", company="Acme", closed_at=None, baseline=False, text=RAW_TEXT, reopenings=()
) -> RawPosting:
    return RawPosting(
        source="hrmos",
        source_id=source_id,
        company=company,
        url=f"https://example.com/{source_id}",
        title="t",
        posted_at="2026-03-24",
        first_seen_at="2026-11-29",
        fetched_at="2026-11-29T07:00:00Z",
        raw_sha256="a" * 64,
        text=text,
        closed_at=closed_at,
        baseline=baseline,
        reopenings=reopenings,
    )


def job(source_id="acme-1", role="backend") -> dict:
    return {
        "schema_version": 8,
        "job_id": f"hrmos-{source_id}",
        "company": "Acme",
        "first_seen_at": "2026-11-29",
        "sources": [
            {
                "source": "hrmos",
                "source_id": source_id,
                "url": f"https://example.com/{source_id}",
                "fetched_at": "2026-11-29T07:00:00Z",
                "raw_sha256": "a" * 64,
            }
        ],
        "extracted_at": "2026-12-04T15:41:58Z",
        "extraction_model": "model-a",
        "extracted": {
            "title_ja": "バックエンドエンジニア",
            "role": role,
            "japanese_level": "business",
            "japanese_source_text": ["日本語ビジネスレベル必須。"],
            "jlpt_min": "unknown",
            "salary_min": 500,
            "salary_max": 900,
            "salary_monthly_min": "unknown",
            "salary_monthly_max": "unknown",
            "new_requirements": ["ネットワークの経験"],
            "new_benefits": [],
            "posted_at": "2026-03-24",
            "stack_required": ["Go"],
            "stack_any_of": [],
            "english_level": "unknown",
            "language_either": "no",
            "overseas_application": "unknown",
            "visa_support": "unknown",
            "experience_years_min": 2,
            "engagement": "in_house",
        },
        "translation": {
            "title_ko": "백엔드 엔지니어",
            "summary_ko": {"text": "요약이다.", "points": ["하나"]},
            "required_ko": ["경험 2년"],
        },
    }


class FakeJobs:
    def __init__(self, *jobs):
        self._jobs = {job["job_id"]: job for job in jobs}

    def load(self, job_id):
        return self._jobs.get(job_id)


def publish(
    tmp_path, raws, jobs, companies=None, duplicates=None, changes=None, facts_only=(), boards=(),
    today=date(2026, 12, 9), monthly_texts=None, articles=(),
) -> tuple[int, list[str]]:
    lines = []
    failures = publish_jobs(
        raws,
        FakeJobs(*jobs),
        {"Acme": ACME} if companies is None else companies,
        FilePublishedStore(tmp_path),
        today=today,
        report=lines.append,
        duplicates=duplicates,
        changes=changes,
        facts_only=facts_only,
        boards=boards,
        monthly_texts=monthly_texts,
        articles=articles,
    )
    return failures, lines


def read(tmp_path, name):
    return json.loads((tmp_path / "published" / name).read_text(encoding="utf-8"))


def test_publishes_without_raw_text(tmp_path):
    assert publish(tmp_path, [raw(baseline=True)], [job()])[0] == 0

    written = "".join(
        path.read_text(encoding="utf-8") for path in (tmp_path / "published").rglob("*.json")
    )
    assert "社内の事情" not in written
    assert "raw_sha256" not in written and "a" * 64 not in written
    assert "fetched_at" not in written

    detail = read(tmp_path, "jobs/hrmos-acme-1.json")
    assert detail["status"] == "open" and detail["closed_at"] is None
    assert detail["baseline"] is True
    assert detail["company"]["category"] == "업무용 SaaS"
    assert detail["company"]["remote"] == "partial"
    assert detail["language"] == "ja"
    assert detail["sources"] == [
        {
            "source": "hrmos",
            "source_id": "acme-1",
            "url": "https://example.com/acme-1",
            "language": "ja",
        }
    ]
    # The quoted requirement is shown next to its translation.
    assert detail["extracted"]["japanese_source_text"] == ["日本語ビジネスレベル必須。"]
    assert detail["translation"]["required_ko"] == ["경험 2년"]

    (summary,) = read(tmp_path, "jobs.json")
    assert summary["job_id"] == "hrmos-acme-1"
    assert (summary["company"], summary["company_category"]) == ("Acme", "업무용 SaaS")
    assert (summary["title_ko"], summary["role"]) == ("백엔드 엔지니어", "backend")
    assert summary["japanese_level"] == "business" and summary["posted_at"] == "2026-03-24"
    assert "japanese_source_text" not in summary and "new_requirements" not in summary


def test_writes_a_report_for_each_finished_week(tmp_path):
    (tmp_path / "published" / "reports" / "weekly").mkdir(parents=True)
    (tmp_path / "published" / "reports" / "weekly" / "2026-11-23.json").write_text("{}")

    publish(tmp_path, [raw(closed_at="2026-12-03")], [job()])

    reports = sorted(path.name for path in (tmp_path / "published/reports/weekly").iterdir())
    assert reports == ["2026-11-30.json"]
    assert read(tmp_path, "reports/weekly/2026-11-30.json")["closed_job_ids"] == ["hrmos-acme-1"]


MONTH_TEXT = {
    "title": "백엔드 공고가 가장 많았다",
    "lead": "12월에는 백엔드 공고가 가장 많이 올라왔습니다.",
    "summary": ["하나입니다.", "둘입니다.", "셋입니다."],
    "notes": {
        "scale": "규모입니다.",
        "language": "언어입니다.",
        "pay": "연봉입니다.",
        "engagement": "사업 형태입니다.",
        "stack": {**dict.fromkeys(ROLE_GROUPS, ""), "backend": "Go가 많습니다."},
    },
}


def test_a_month_is_published_once_its_text_is_written_and_complete(tmp_path):
    january = date(2027, 1, 5)
    monthly = tmp_path / "published" / "reports" / "monthly"

    _, lines = publish(tmp_path, [raw()], [job()], today=january)
    assert list(monthly.iterdir()) == []
    assert "monthly report 2026-12: no text yet, not published" in lines

    unfinished = {**MONTH_TEXT, "summary": ["하나입니다."]}
    _, lines = publish(tmp_path, [raw()], [job()], today=january, monthly_texts={"2026-12": unfinished})
    assert list(monthly.iterdir()) == []
    assert "monthly report 2026-12: not published: summary is not 3 sentences" in lines

    publish(tmp_path, [raw()], [job()], today=january, monthly_texts={"2026-12": MONTH_TEXT})
    report = read(tmp_path, "reports/monthly/2026-12.json")
    assert report["text"]["title"] == "백엔드 공고가 가장 많았다"
    assert (report["open_count"], report["sources"][0]["source"]) == (1, "company_pages")
    assert report["articles"] == []

    # The text lists the articles a person kept; they are published in that order, without counts.
    def article(name, **fields):
        return {"url": f"https://{name}.example/a", "site": f"{name}.example", "title": name,
                "posted_at": "2026-12-10", "bookmarks": 100, **fields}

    picks = [{"url": "https://kept.example/a", "title": "kept"}, {"url": "https://gone.example/a"},
             {"url": "https://top.example/a"}]
    publish(
        tmp_path, [raw()], [job()], today=january,
        monthly_texts={"2026-12": {**MONTH_TEXT, "articles": picks}},
        articles=[article("top", bookmarks=900), article("kept", title_ko="남긴 글"), article("dropped")],
    )
    report = read(tmp_path, "reports/monthly/2026-12.json")
    assert report["articles"] == [
        {"url": "https://kept.example/a", "title": "kept", "site": "kept.example", "title_ko": "남긴 글"},
        {"url": "https://top.example/a", "title": "top", "site": "top.example"},
    ]
    assert "articles" not in report["text"]


def test_publishes_the_day_the_source_gives_now(tmp_path):
    """A job extracted before the day moved must not keep the old day on the site."""
    publish(tmp_path, [replace(raw(), posted_at="2026-03-25")], [job()])
    assert read(tmp_path, "jobs/hrmos-acme-1.json")["extracted"]["posted_at"] == "2026-03-25"
    assert read(tmp_path, "jobs.json")[0]["posted_at"] == "2026-03-25"


def test_a_closed_posting_loses_its_translated_body(tmp_path):
    publish(tmp_path, [raw(closed_at="2026-12-02")], [job()])
    detail = read(tmp_path, "jobs/hrmos-acme-1.json")
    assert (detail["status"], detail["closed_at"]) == ("closed", "2026-12-02")
    assert detail["translation"] == {"title_ko": "백엔드 엔지니어"}
    assert detail["extracted"]["role"] == "backend"
    assert read(tmp_path, "jobs.json")[0]["status"] == "closed"


def test_a_facts_only_source_is_published_without_translation_or_quotes(tmp_path):
    """A board that forbids copying gets its title, the values read from it and its link."""
    posting = job()
    posting["extracted"] |= {"bonus": "yes", "pay_example_source_text": ["年収例：650万円（28歳）"]}
    publish(tmp_path, [raw()], [posting], facts_only={"hrmos"})
    detail = read(tmp_path, "jobs/hrmos-acme-1.json")
    assert detail["disclosure"] == "facts"
    assert (detail["has_pay_example"], detail["extracted"]["pay_example_source_text"]) == (True, [])
    assert detail["extracted"]["bonus"] == "yes"
    assert detail["translation"] == {"title_ko": "バックエンドエンジニア"}
    assert detail["extracted"]["japanese_source_text"] == []
    assert (detail["extracted"]["japanese_level"], detail["extracted"]["salary_max"]) == (
        "business",
        900,
    )
    assert detail["sources"][0]["url"] == "https://example.com/acme-1"
    published = json.dumps(detail, ensure_ascii=False)
    assert "요약이다" not in published and "日本語ビジネスレベル必須" not in published
    summary = read(tmp_path, "jobs.json")[0]
    assert (summary["disclosure"], summary["title_ko"]) == ("facts", "バックエンドエンジニア")
    assert "bonus" not in summary


def test_a_job_board_posting_is_published_under_an_employer_outside_the_company_list(tmp_path):
    failures, _ = publish(tmp_path, [raw(company="株式会社ベータ")], [job()], boards={"hrmos"})
    assert failures == 0
    summary = read(tmp_path, "jobs.json")[0]
    assert (summary["company"], summary["company_category"]) == ("株式会社ベータ", "")


def test_leaves_out_postings_that_are_not_engineering(tmp_path):
    raws = [raw("acme-1"), raw("acme-2")]
    publish(tmp_path, raws, [job("acme-1"), job("acme-2")])
    assert (tmp_path / "published" / "jobs" / "hrmos-acme-2.json").exists()

    # Reclassified since the last run: its published record goes away too.
    failures, lines = publish(tmp_path, raws, [job("acme-1"), job("acme-2", "not_engineering")])
    assert failures == 0 and "1 published" in lines[-1]
    assert [summary["job_id"] for summary in read(tmp_path, "jobs.json")] == ["hrmos-acme-1"]
    assert not (tmp_path / "published" / "jobs" / "hrmos-acme-2.json").exists()


def test_skips_postings_waiting_for_extraction(tmp_path):
    failures, lines = publish(tmp_path, [raw("acme-1"), raw("acme-2")], [job("acme-1")])
    assert failures == 0
    assert "hrmos-acme-2: not extracted yet" in lines and "1 not extracted yet" in lines[-1]
    assert [summary["job_id"] for summary in read(tmp_path, "jobs.json")] == ["hrmos-acme-1"]


def test_publishes_nothing_when_a_company_is_unknown(tmp_path):
    publish(tmp_path, [raw("acme-1")], [job("acme-1")])

    failures, lines = publish(tmp_path, [raw("acme-1")], [job("acme-1")], companies={})
    assert failures == 1 and "not in the company list" in lines[0]
    # What was published before is still there, untouched.
    assert len(read(tmp_path, "jobs.json")) == 1


ENGLISH_TEXT = (
    "Backend Engineer at 株式会社Acme\n"
    "You will build payment services with Kotlin and Spring Boot on AWS.\n"
)
JAPANESE_TEXT = "バックエンドエンジニア\nKotlin、Spring Boot、AWS、MySQL、Kubernetesでの開発経験\n"


def test_tells_the_language_a_posting_is_written_in(tmp_path):
    raws = [raw("acme-1", text=JAPANESE_TEXT), raw("acme-2", text=ENGLISH_TEXT)]
    publish(tmp_path, raws, [job("acme-1"), job("acme-2")])
    assert [summary["language"] for summary in read(tmp_path, "jobs.json")] == ["ja", "en"]


def test_folds_a_duplicate_into_the_posting_it_repeats(tmp_path):
    raws = [raw("acme-1", text=JAPANESE_TEXT), raw("acme-2", text=ENGLISH_TEXT)]
    jobs = [job("acme-1"), job("acme-2")]
    pairs = {"hrmos-acme-2": "hrmos-acme-1"}

    failures, lines = publish(tmp_path, raws, jobs, duplicates=pairs)
    assert failures == 0 and "1 published" in lines[-1] and "1 merged" in lines[-1]
    assert [summary["job_id"] for summary in read(tmp_path, "jobs.json")] == ["hrmos-acme-1"]
    assert not (tmp_path / "published" / "jobs" / "hrmos-acme-2.json").exists()
    # The kept posting links to both editions.
    assert [
        (source["url"], source["language"])
        for source in read(tmp_path, "jobs/hrmos-acme-1.json")["sources"]
    ] == [("https://example.com/acme-1", "ja"), ("https://example.com/acme-2", "en")]


def test_a_duplicate_stays_when_the_kept_posting_is_gone(tmp_path):
    pairs = {"hrmos-acme-2": "hrmos-acme-1"}

    # The Japanese edition closed first: the English one is still a posting to apply to.
    raws = [raw("acme-1", closed_at="2026-12-02"), raw("acme-2", text=ENGLISH_TEXT)]
    publish(tmp_path, raws, [job("acme-1"), job("acme-2")], duplicates=pairs)
    assert [(s["job_id"], s["status"]) for s in read(tmp_path, "jobs.json")] == [
        ("hrmos-acme-1", "closed"),
        ("hrmos-acme-2", "open"),
    ]

    # The kept edition is not published at all.
    publish(tmp_path, [raw("acme-2", text=ENGLISH_TEXT)], [job("acme-2")], duplicates=pairs)
    assert [s["job_id"] for s in read(tmp_path, "jobs.json")] == ["hrmos-acme-2"]

    # The English edition closed: it goes, and its dead link is not added.
    raws = [raw("acme-1"), raw("acme-2", closed_at="2026-12-02", text=ENGLISH_TEXT)]
    publish(tmp_path, raws, [job("acme-1"), job("acme-2")], duplicates=pairs)
    assert [s["job_id"] for s in read(tmp_path, "jobs.json")] == ["hrmos-acme-1"]
    assert len(read(tmp_path, "jobs/hrmos-acme-1.json")["sources"]) == 1


def test_reads_the_company_list(tmp_path):
    path = tmp_path / "companies.csv"
    path.write_text(
        "기업,분류,주요 기업,기술 블로그 피드,채용 페이지,원격 근무,원격 근무 출처,블로그 확인 상태,비고\n"
        'Acme,업무용 SaaS,제안,https://example.com/feed,https://example.com/jobs,partial,'
        'https://example.com/recruit,확인,"쉼표, 있는 비고"\n'
        "Bolt,게임,,,,,,,\n",
        encoding="utf-8",
    )
    companies = read_companies(path)
    assert companies["Acme"] == Company(
        "Acme", "업무용 SaaS", True, "https://example.com/jobs", "partial",
        "https://example.com/recruit",
    )
    assert companies["Bolt"] == Company("Bolt", "게임", False, None, None, None)


def test_publishes_reopenings_and_changes(tmp_path):
    raws = [raw(reopenings=(Reopening("2026-11-10", "2026-12-01"),)), raw("acme-2")]
    changes = {"hrmos-acme-1": [Change("hrmos-acme-1", "2026-12-08", "salary_max", 800, 900)]}
    assert publish(tmp_path, raws, [job(), job("acme-2")], changes=changes)[0] == 0

    detail = read(tmp_path, "jobs/hrmos-acme-1.json")
    assert detail["reopenings"] == [{"closed_at": "2026-11-10", "reopened_at": "2026-12-01"}]
    (event,) = detail["changes"]
    assert (event["date"], event["kind"]) == ("2026-12-08", "salary")
    assert (event["before"]["salary_min"], event["before"]["salary_max"]) == (500, 800)
    assert event["after"]["salary_max"] == 900

    changed, quiet = read(tmp_path, "jobs.json")
    assert changed["reopened_at"] == "2026-12-01"
    assert changed["salary_changed_at"] == "2026-12-08"
    assert changed["japanese_changed_at"] is None
    assert quiet["reopened_at"] is None and quiet["salary_changed_at"] is None
    assert "changes" not in changed and read(tmp_path, "jobs/hrmos-acme-2.json")["changes"] == []
