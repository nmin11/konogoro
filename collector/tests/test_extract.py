from dataclasses import replace

from konogoro_collector.core.extract import (
    build_job,
    extract_jobs,
    job_id_for,
    missing_quotes,
)
from konogoro_collector.core.models import Change, RawPosting
from konogoro_collector.core.ports import ExtractionError


def raw(source_id="acme-1", posted_at="2026-03-24", sha="a" * 64, changed_at=None) -> RawPosting:
    return RawPosting(
        source="hrmos",
        source_id=source_id,
        company="Acme",
        url=f"https://example.com/{source_id}",
        title="t",
        posted_at=posted_at,
        first_seen_at="2026-11-29",
        fetched_at="2026-11-29T07:00:00Z",
        raw_sha256=sha,
        text="本文",
        changed_at=changed_at,
    )


def output(posted_at="unknown", salary_max=800):
    return {
        "extracted": {"role": "backend", "posted_at": posted_at, "salary_max": salary_max},
        "translation": {"title_ko": "제목"},
        "model": "model-a",
    }


class FakeExtractor:
    def __init__(self, broken=()):
        self.calls, self.translated = [], []
        self._broken = set(broken)

    def extract(self, text, translate=True):
        self.calls.append(text)
        self.translated.append(translate)
        if len(self.calls) in self._broken:
            raise ExtractionError("refused")
        return output() if translate else {**output(), "translation": None}


class FakeJobs:
    def __init__(self, existing=None):
        self.saved = dict(existing or {})

    def load(self, job_id):
        return self.saved.get(job_id)

    def save(self, job_id, job):
        self.saved[job_id] = job


class FakeValidator:
    def __init__(self, errors=()):
        self._errors = list(errors)

    def errors(self, job):
        return self._errors


def run(raws, extractor=None, jobs=None, validator=None, **kwargs):
    extractor, jobs, lines = extractor or FakeExtractor(), jobs or FakeJobs(), []
    failures = extract_jobs(
        raws,
        extractor,
        jobs,
        validator or FakeValidator(),
        now=lambda: "2026-11-29T08:00:00Z",
        report=lines.append,
        **kwargs,
    )
    return failures, extractor, jobs, lines


def test_build_job_adds_what_the_collector_knows():
    job = build_job(raw(), output(), "2026-11-29T08:00:00Z")
    assert job["job_id"] == "hrmos-acme-1"
    assert job["company"] == "Acme"
    assert job["first_seen_at"] == "2026-11-29"
    assert job["sources"] == [
        {
            "source": "hrmos",
            "source_id": "acme-1",
            "url": "https://example.com/acme-1",
            "fetched_at": "2026-11-29T07:00:00Z",
            "raw_sha256": "a" * 64,
        }
    ]
    assert job["translation"] == {"title_ko": "제목"}


def test_a_job_up_to_date_still_follows_the_day_the_source_gives():
    """The day moved while the text stayed: no model is asked, and the job has the new day."""
    _, _, jobs, _ = run([raw(posted_at="2026-03-24")])
    _, extractor, jobs, lines = run([raw(posted_at="2026-03-25")], jobs=jobs)
    assert extractor.calls == []
    assert jobs.saved["hrmos-acme-1"]["extracted"]["posted_at"] == "2026-03-25"
    assert lines == ["hrmos-acme-1: up to date, posted_at now 2026-03-25"]


def test_posting_date_from_the_source_wins_over_the_model():
    assert build_job(raw(), output("2020-01-01"), "x")["extracted"]["posted_at"] == "2026-03-24"
    assert build_job(raw(posted_at=None), output("2020-01-01"), "x")["extracted"]["posted_at"] == "2020-01-01"


def test_extracts_and_saves():
    failures, extractor, jobs, lines = run([raw()])
    assert failures == 0
    assert extractor.calls == ["本文"]
    assert jobs.saved["hrmos-acme-1"]["extracted_at"] == "2026-11-29T08:00:00Z"
    assert lines == ["hrmos-acme-1: extracted"]


def test_skips_jobs_extracted_from_the_same_raw_text():
    current = build_job(raw(), output(), "earlier")
    failures, extractor, jobs, lines = run([raw()], jobs=FakeJobs({job_id_for(raw()): current}))
    assert extractor.calls == []
    assert lines == ["hrmos-acme-1: up to date"]

    _, extractor, _, _ = run([raw(sha="b" * 64)], jobs=FakeJobs({job_id_for(raw()): current}))
    assert len(extractor.calls) == 1

    _, extractor, _, _ = run([raw()], jobs=FakeJobs({job_id_for(raw()): current}), force=True)
    assert len(extractor.calls) == 1


class FakeChanges:
    def __init__(self):
        self.added = []

    def add(self, changes):
        self.added.extend(changes)


def test_records_what_changed_with_the_text_and_only_then():
    def rerun(stored, **kwargs):
        log = FakeChanges()
        lines = run(
            [raw(sha="b" * 64, changed_at="2026-12-08")],
            jobs=FakeJobs({"hrmos-acme-1": stored}),
            changes=log,
            **kwargs,
        )[3]
        return log.added, lines

    earlier = build_job(raw(), output(salary_max=700), "earlier")
    added, lines = rerun(earlier)
    assert added == [Change("hrmos-acme-1", "2026-12-08", "salary_max", 700, 800)]
    assert lines == ["hrmos-acme-1: extracted, changed: salary_max"]

    same_text = build_job(raw(sha="b" * 64), output(salary_max=700), "earlier")
    assert rerun(same_text, force=True)[0] == []
    assert rerun(earlier | {"schema_version": 7})[0] == []


def test_a_failed_extraction_does_not_stop_the_rest():
    failures, _, jobs, lines = run([raw("acme-1"), raw("acme-2")], extractor=FakeExtractor(broken=[1]))
    assert failures == 1
    assert list(jobs.saved) == ["hrmos-acme-2"]
    assert lines[0] == "hrmos-acme-1: failed: refused"


def test_invalid_output_is_not_saved():
    failures, _, jobs, lines = run([raw()], validator=FakeValidator(["extracted/role: bad"]))
    assert failures == 1
    assert jobs.saved == {}
    assert lines == ["hrmos-acme-1: invalid: extracted/role: bad"]


def test_job_records_the_model_that_extracted_it():
    assert build_job(raw(), output(), "2026-11-30T00:00:00Z")["extraction_model"] == "model-a"


def test_quotes_must_each_be_found_whole_in_the_raw_text():
    job = {
        "extracted": {
            "japanese_source_text": ["日本語ビジネスレベル"],
            "english_source_text": ["英語力", "TOEIC 700点以上"],
            "visa_source_text": [],
        }
    }

    assert missing_quotes(job, "- 日本語ビジネスレベル\n- 英語力\n- TOEIC700点以上") == [
        "english_source_text"
    ]


def test_a_facts_only_source_is_extracted_without_translation():
    board = replace(raw("9"), source="green")
    _, extractor, jobs, _ = run([raw(), board], facts_only={"green"})
    assert extractor.translated == [True, False]
    assert jobs.saved["hrmos-acme-1"]["translation"] == {"title_ko": "제목"}
    assert jobs.saved["green-9"]["translation"] is None
    assert jobs.saved["green-9"]["extracted"]["role"] == "backend"


def test_a_limit_counts_only_postings_not_yet_extracted():
    done = build_job(raw("acme-1"), output(), "earlier")
    raws = [raw("acme-1"), raw("acme-2"), raw("acme-3"), raw("acme-4")]
    _, extractor, jobs, _ = run(raws, jobs=FakeJobs({"hrmos-acme-1": done}), limit=2)
    assert len(extractor.calls) == 2
    assert set(jobs.saved) == {"hrmos-acme-1", "hrmos-acme-2", "hrmos-acme-3"}

    _, extractor, jobs, _ = run(raws, jobs=jobs, limit=2)
    assert len(extractor.calls) == 1
    assert "hrmos-acme-4" in jobs.saved


def test_an_either_or_group_left_with_one_tech_becomes_required():
    answer = output()
    answer["extracted"].update(
        stack_required=["React"], stack_any_of=[["TypeScript"], ["AWS", "GCP"], ["React"]]
    )
    job = build_job(raw(), answer, "2026-11-29T08:00:00Z")
    assert job["extracted"]["stack_required"] == ["React", "TypeScript"]
    assert job["extracted"]["stack_any_of"] == [["AWS", "GCP"]]
