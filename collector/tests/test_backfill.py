from konogoro_collector.core.backfill import backfill_jobs
from konogoro_collector.core.extract import SCHEMA_VERSION
from konogoro_collector.core.models import RawPosting
from konogoro_collector.core.ports import ExtractionError

QUOTES = {
    "fixed_overtime_source_text": ["固定残業手当：123,850円/月（40時間分）"],
    "bonus_source_text": [],
    "retirement_source_text": ["企業型確定拠出年金（30,000円/月）"],
    "pay_example_source_text": ["年収例：650万円（28歳）", "年収例：800万円（35歳）"],
}
QUESTION = """\
fixed_overtime:
- 固定残業手当：123,850円/月（40時間分）
retirement:
- 企業型確定拠出年金（30,000円/月）
examples:
- 年収例：650万円（28歳）
- 年収例：800万円（35歳）"""
ANSWER = {
    "fixed_overtime": "월 123,850엔 (40시간분)",
    "bonus": "상여 있음",
    "retirement": "기업형 확정거출연금 (월 30,000엔)",
    "examples": ["28세 연봉 650만 엔", "35세 연봉 800만 엔"],
}
PAY_KO = ANSWER | {"bonus": None}
NOTHING = {"fixed_overtime": None, "bonus": None, "retirement": None, "examples": []}


def raw(source_id="acme-1", sha="a" * 64) -> RawPosting:
    return RawPosting(
        source="hrmos",
        source_id=source_id,
        company="Acme",
        url=f"https://example.com/{source_id}",
        title="t",
        posted_at="2026-10-01",
        first_seen_at="2026-12-10",
        fetched_at="2026-12-10T07:00:00Z",
        raw_sha256=sha,
        text="the posting itself is not read",
    )


def stored(source_id="acme-1", version=SCHEMA_VERSION - 1, role="backend", sha="a" * 64, **more):
    return {
        "schema_version": version,
        "job_id": f"hrmos-{source_id}",
        "sources": [{"source": "hrmos", "source_id": source_id, "raw_sha256": sha}],
        "extraction_model": "model-a",
        "extracted": {"role": role, "salary_max": 800} | QUOTES,
        "translation": {"title_ko": "제목"},
    } | more


class FakeExtractor:
    def __init__(self, answer=ANSWER, broken=()):
        self.calls, self._answer, self._broken = [], answer, set(broken)

    def extract(self, text, translate=True):
        self.calls.append(text)
        if len(self.calls) in self._broken:
            raise ExtractionError("refused")
        return {"translation": {"pay_ko": self._answer}, "model": "model-b"}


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


def test_translates_the_quoted_passages_and_keeps_everything_else():
    jobs = FakeJobs(stored())
    failures, extractor, lines = run([raw()], jobs)

    assert failures == 0 and extractor.calls == [QUESTION]
    assert jobs.saved["hrmos-acme-1"] == stored(
        version=SCHEMA_VERSION, translation={"title_ko": "제목", "pay_ko": PAY_KO}
    )
    assert lines == ["hrmos-acme-1: filled in, 4 lines"]


def test_leaves_alone_what_is_current_and_what_extract_has_to_redo():
    jobs = FakeJobs(
        stored("done", version=SCHEMA_VERSION),
        stored("older", version=SCHEMA_VERSION - 2),
        stored("edited", sha="b" * 64),
    )
    failures, extractor, lines = run([raw("done"), raw("older"), raw("edited"), raw("new")], jobs)

    assert failures == 0 and extractor.calls == [] and jobs.written == []
    assert lines == [
        "hrmos-done: up to date",
        f"hrmos-older: schema {SCHEMA_VERSION - 2}, left to extract",
        "hrmos-edited: text changed, left to extract",
        "hrmos-new: not extracted yet, left to extract",
    ]


def test_nothing_is_asked_where_there_is_nothing_to_translate():
    """A facts-only posting has no translation, and the others here have nothing to put into Korean."""
    silent = stored("silent")
    silent["extracted"] = {"role": "backend"}
    jobs = FakeJobs(stored("facts", translation=None), stored("sales", role="not_engineering"), silent)
    _, extractor, lines = run([raw("facts"), raw("sales"), raw("silent")], jobs)

    assert extractor.calls == []
    assert jobs.saved["hrmos-facts"] == stored("facts", version=SCHEMA_VERSION, translation=None)
    assert jobs.saved["hrmos-sales"]["translation"]["pay_ko"] == NOTHING
    assert jobs.saved["hrmos-silent"]["translation"]["pay_ko"] == NOTHING
    assert lines[0] == "hrmos-facts: not translated, left as it is"


def test_a_failure_or_an_invalid_answer_leaves_the_job_as_it_was():
    jobs = FakeJobs(stored("acme-1"), stored("acme-2"))
    failures, _, lines = run([raw("acme-1"), raw("acme-2")], jobs, FakeExtractor(broken=[1]))
    assert failures == 1 and jobs.written == ["hrmos-acme-2"]
    assert lines[0] == "hrmos-acme-1: failed: refused"
    assert jobs.saved["hrmos-acme-1"] == stored("acme-1")

    class Rejects:
        def errors(self, job):
            return ["translation/pay_ko/bonus: wrong"]

    jobs = FakeJobs(stored())
    failures, _, lines = run([raw()], jobs, validator=Rejects())
    assert failures == 1 and jobs.written == []
    assert lines == ["hrmos-acme-1: invalid: translation/pay_ko/bonus: wrong"]


def test_a_limit_takes_the_next_jobs_on_the_next_run():
    jobs = FakeJobs(stored("acme-1"), stored("acme-2"), stored("acme-3"))
    raws = [raw("acme-1"), raw("acme-2"), raw("acme-3")]
    run(raws, jobs, limit=2)
    assert jobs.written == ["hrmos-acme-1", "hrmos-acme-2"]
    run(raws, jobs, limit=2)
    assert jobs.written == ["hrmos-acme-1", "hrmos-acme-2", "hrmos-acme-3"]


def test_examples_that_do_not_pair_with_their_passages_are_reported():
    merged = ANSWER | {"examples": ["28세 650만 엔, 35세 800만 엔"]}
    _, _, lines = run([raw()], FakeJobs(stored()), FakeExtractor(answer=merged))
    assert lines == ["hrmos-acme-1: filled in, 3 lines, 1 examples for 2 passages"]
