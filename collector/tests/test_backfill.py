from konogoro_collector.core.backfill import backfill_jobs
from konogoro_collector.core.extract import SCHEMA_VERSION
from konogoro_collector.core.models import RawPosting
from konogoro_collector.core.ports import ExtractionError

TEXT = "月給には45時間分の固定残業代を含みます。賞与は年2回、退職金制度あり。"

ANSWER = {
    "fixed_overtime": "yes",
    "fixed_overtime_hours": 45,
    "fixed_overtime_pay_min": "unknown",
    "fixed_overtime_pay_max": "unknown",
    "fixed_overtime_source_text": ["45時間分の固定残業代"],
    "bonus": "yes",
    "bonus_times": 2,
    "bonus_months": "unknown",
    "bonus_source_text": ["賞与は年2回"],
    "retirement_pay": "yes",
    "retirement_source_text": ["退職金制度あり"],
    "pay_example_source_text": [],
    "salary_monthly_min": 45,
    "salary_monthly_max": 60,
}


def raw(source_id="acme-1", sha="a" * 64) -> RawPosting:
    return RawPosting(
        source="green",
        source_id=source_id,
        company="Acme",
        url=f"https://example.com/{source_id}",
        title="t",
        posted_at="2026-10-01",
        first_seen_at="2026-12-10",
        fetched_at="2026-12-10T07:00:00Z",
        raw_sha256=sha,
        text=TEXT,
    )


def stored(source_id="acme-1", version=SCHEMA_VERSION - 1, role="backend", sha="a" * 64):
    return {
        "schema_version": version,
        "job_id": f"green-{source_id}",
        "sources": [{"source": "green", "source_id": source_id, "raw_sha256": sha}],
        "extraction_model": "model-a",
        "extracted": {"role": role, "salary_max": 800, "salary_monthly_min": 35},
        "translation": {"title_ko": "제목"},
    }


class FakeExtractor:
    def __init__(self, quote="賞与は年2回", broken=()):
        self.calls, self._quote, self._broken = [], quote, set(broken)

    def extract(self, text, translate=True):
        self.calls.append(text)
        if len(self.calls) in self._broken:
            raise ExtractionError("refused")
        return {
            "extracted": ANSWER | {"bonus_source_text": [self._quote]},
            "translation": None,
            "model": "model-b",
        }


class FakeJobs:
    def __init__(self, *jobs):
        self.saved = {job["job_id"]: job for job in jobs}
        self.written = []

    def load(self, job_id):
        return self.saved.get(job_id)

    def save(self, job_id, job):
        self.saved[job_id] = job
        self.written.append(job_id)


class NoErrors:
    def errors(self, job):
        return []


def run(raws, jobs, extractor=None, validator=None, **kwargs):
    extractor, lines = extractor or FakeExtractor(), []
    failures = backfill_jobs(
        raws, extractor, jobs, validator or NoErrors(), report=lines.append, **kwargs
    )
    return failures, extractor, lines


def test_fills_in_the_added_fields_and_keeps_everything_else():
    jobs = FakeJobs(stored())
    failures, extractor, lines = run([raw()], jobs)

    assert failures == 0 and extractor.calls == [TEXT]
    assert jobs.saved["green-acme-1"] == stored(version=SCHEMA_VERSION) | {
        "extracted": {"role": "backend", "salary_max": 800} | ANSWER
    }
    assert lines == ["green-acme-1: filled in, yes"]


def test_leaves_alone_what_is_current_and_what_extract_has_to_redo():
    jobs = FakeJobs(
        stored("done", version=SCHEMA_VERSION),
        stored("older", version=SCHEMA_VERSION - 2),
        stored("edited", sha="b" * 64),
    )
    failures, extractor, lines = run([raw("done"), raw("older"), raw("edited"), raw("new")], jobs)

    assert failures == 0 and extractor.calls == [] and jobs.written == []
    assert lines == [
        "green-done: up to date",
        f"green-older: schema {SCHEMA_VERSION - 2}, left to extract",
        "green-edited: text changed, left to extract",
        "green-new: not extracted yet, left to extract",
    ]


def test_a_posting_that_is_not_published_is_not_asked_about():
    jobs = FakeJobs(stored(role="not_engineering"))
    _, extractor, _ = run([raw()], jobs)

    assert extractor.calls == []
    job = jobs.saved["green-acme-1"]
    assert job["schema_version"] == SCHEMA_VERSION
    assert job["extracted"]["bonus"] == job["extracted"]["fixed_overtime_hours"] == "unknown"
    assert job["extracted"]["retirement_source_text"] == []
    assert job["extracted"]["salary_monthly_min"] == 35


def test_a_failure_or_an_invalid_answer_leaves_the_job_as_it_was():
    jobs = FakeJobs(stored("acme-1"), stored("acme-2"))
    failures, _, lines = run([raw("acme-1"), raw("acme-2")], jobs, FakeExtractor(broken=[1]))
    assert failures == 1 and jobs.written == ["green-acme-2"]
    assert lines[0] == "green-acme-1: failed: refused"
    assert jobs.saved["green-acme-1"] == stored("acme-1")

    class Rejects:
        def errors(self, job):
            return ["extracted/bonus: wrong"]

    jobs = FakeJobs(stored())
    failures, _, lines = run([raw()], jobs, validator=Rejects())
    assert failures == 1 and jobs.written == []
    assert lines == ["green-acme-1: invalid: extracted/bonus: wrong"]


def test_a_limit_takes_the_next_jobs_on_the_next_run():
    jobs = FakeJobs(stored("acme-1"), stored("acme-2"), stored("acme-3"))
    raws = [raw("acme-1"), raw("acme-2"), raw("acme-3")]
    run(raws, jobs, limit=2)
    assert jobs.written == ["green-acme-1", "green-acme-2"]
    run(raws, jobs, limit=2)
    assert jobs.written == ["green-acme-1", "green-acme-2", "green-acme-3"]


def test_a_quote_that_is_not_in_the_text_is_reported():
    _, _, lines = run([raw()], FakeJobs(stored()), FakeExtractor(quote="賞与年2回"))
    assert lines == ["green-acme-1: filled in, yes, not verbatim: bonus_source_text"]
