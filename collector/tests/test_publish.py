import json

from konogoro_collector.adapters.companies import read_companies
from konogoro_collector.adapters.files import FilePublishedStore
from konogoro_collector.core.models import Company, RawPosting
from konogoro_collector.core.publish import publish_jobs

RAW_TEXT = "日本語ビジネスレベル必須。\n社内の事情をここに書く。\n"
ACME = Company("Acme", "업무용 SaaS", False, "https://example.com/jobs", "partial", None)


def raw(source_id="acme-1", company="Acme", closed_at=None, baseline=False) -> RawPosting:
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
        text=RAW_TEXT,
        closed_at=closed_at,
        baseline=baseline,
    )


def job(source_id="acme-1", role="backend") -> dict:
    return {
        "schema_version": 5,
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
            "new_requirements": ["ネットワークの経験"],
            "new_benefits": [],
            "posted_at": "2026-03-24",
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


def publish(tmp_path, raws, jobs, companies=None) -> tuple[int, list[str]]:
    lines = []
    failures = publish_jobs(
        raws,
        FakeJobs(*jobs),
        {"Acme": ACME} if companies is None else companies,
        FilePublishedStore(tmp_path),
        report=lines.append,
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
    assert detail["sources"] == [
        {"source": "hrmos", "source_id": "acme-1", "url": "https://example.com/acme-1"}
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


def test_a_closed_posting_loses_its_translated_body(tmp_path):
    publish(tmp_path, [raw(closed_at="2026-12-02")], [job()])
    detail = read(tmp_path, "jobs/hrmos-acme-1.json")
    assert (detail["status"], detail["closed_at"]) == ("closed", "2026-12-02")
    assert detail["translation"] == {"title_ko": "백엔드 엔지니어"}
    assert detail["extracted"]["role"] == "backend"
    assert read(tmp_path, "jobs.json")[0]["status"] == "closed"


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
