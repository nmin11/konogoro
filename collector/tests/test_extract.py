import pytest

from konogoro_collector.core.extract import (
    FallbackExtractor,
    build_job,
    extract_jobs,
    job_id_for,
    missing_quotes,
)
from konogoro_collector.core.models import RawPosting
from konogoro_collector.core.ports import ExtractionError


def raw(source_id="acme-1", posted_at="2026-03-24", sha="a" * 64) -> RawPosting:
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
    )


def output(posted_at="unknown"):
    return {
        "extracted": {"role": "backend", "posted_at": posted_at},
        "translation": {"title_ko": "제목"},
        "model": "model-a",
    }


class FakeExtractor:
    def __init__(self, broken=()):
        self.calls = []
        self._broken = set(broken)

    def extract(self, text):
        self.calls.append(text)
        if len(self.calls) in self._broken:
            raise ExtractionError("refused")
        return output()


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


class NamedExtractor:
    def __init__(self, name, broken=False):
        self.name, self.broken, self.calls = name, broken, 0

    def extract(self, text):
        self.calls += 1
        if self.broken:
            raise ExtractionError(f"{self.name} hit its limit")
        return {**output(), "model": self.name}


def test_fallback_is_used_only_when_the_preferred_model_fails():
    first, second = NamedExtractor("first"), NamedExtractor("second")
    extractor = FallbackExtractor([first, second], report=lambda line: None)

    assert extractor.extract("本文")["model"] == "first"
    assert second.calls == 0

    first.broken = True
    assert extractor.extract("本文")["model"] == "second"


def test_preferred_model_is_dropped_after_failing_in_a_row():
    first, second = NamedExtractor("first", broken=True), NamedExtractor("second")
    extractor = FallbackExtractor([first, second], patience=2, report=lambda line: None)

    for _ in range(4):
        assert extractor.extract("本文")["model"] == "second"

    assert first.calls == 2


def test_a_recovered_preferred_model_resets_the_count():
    first, second = NamedExtractor("first", broken=True), NamedExtractor("second")
    extractor = FallbackExtractor([first, second], patience=2, report=lambda line: None)

    extractor.extract("本文")
    first.broken = False
    extractor.extract("本文")
    first.broken = True
    extractor.extract("本文")

    assert first.calls == 3


def test_fails_when_every_model_fails():
    extractor = FallbackExtractor(
        [NamedExtractor("first", broken=True), NamedExtractor("second", broken=True)]
    )

    with pytest.raises(ExtractionError, match="first hit its limit; second hit its limit"):
        extractor.extract("本文")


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
