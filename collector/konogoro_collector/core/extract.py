"""Turn collected raw text into job records (schema/job.schema.json)."""

from collections.abc import Callable, Iterable
from typing import Any

from .models import RawPosting
from .ports import ExtractionError, Extractor, JobStore, JobValidator

SCHEMA_VERSION = 5

# Fields holding passages quoted from the raw text.
QUOTE_FIELDS = (
    "japanese_source_text",
    "english_source_text",
    "overseas_source_text",
    "visa_source_text",
    "tech_screening_source_text",
    "aptitude_source_text",
)


def job_id_for(raw: RawPosting) -> str:
    """Postings are not merged across sources yet, so one raw posting is one job."""
    return f"{raw.source}-{raw.source_id}"


def build_job(raw: RawPosting, output: dict[str, Any], extracted_at: str) -> dict[str, Any]:
    extracted = dict(output["extracted"])
    if raw.posted_at:
        # The source's own posting date is a fact; prefer it to the model's reading.
        extracted["posted_at"] = raw.posted_at
    return {
        "schema_version": SCHEMA_VERSION,
        "job_id": job_id_for(raw),
        "company": raw.company,
        "first_seen_at": raw.first_seen_at,
        "sources": [
            {
                "source": raw.source,
                "source_id": raw.source_id,
                "url": raw.url,
                "fetched_at": raw.fetched_at,
                "raw_sha256": raw.raw_sha256,
            }
        ],
        "extracted_at": extracted_at,
        "extraction_model": output["model"],
        "extracted": extracted,
        "translation": output["translation"],
    }


def missing_quotes(job: dict[str, Any], raw_text: str) -> list[str]:
    """Quote fields with a passage that is not in the raw text, so not verbatim."""
    return [
        field
        for field in QUOTE_FIELDS
        if any(quote not in raw_text for quote in job["extracted"].get(field) or [])
    ]


def is_current(job: dict[str, Any] | None, raw: RawPosting) -> bool:
    """True when the stored job was extracted from this exact raw text."""
    return (
        job is not None
        and job.get("schema_version") == SCHEMA_VERSION
        and any(source.get("raw_sha256") == raw.raw_sha256 for source in job.get("sources", []))
    )


def extract_jobs(
    raws: Iterable[RawPosting],
    extractor: Extractor,
    jobs: JobStore,
    validator: JobValidator,
    now: Callable[[], str],
    force: bool = False,
    report: Callable[[str], None] = print,
) -> int:
    """Returns the number of failures.
    Jobs already extracted from the same raw text are skipped unless force is set."""
    failures = 0
    for raw in raws:
        job_id = job_id_for(raw)
        if not force and is_current(jobs.load(job_id), raw):
            report(f"{job_id}: up to date")
            continue
        try:
            job = build_job(raw, extractor.extract(raw.text), now())
        except ExtractionError as error:
            report(f"{job_id}: failed: {error}")
            failures += 1
            continue
        if errors := validator.errors(job):
            report(f"{job_id}: invalid: {'; '.join(errors[:3])}")
            failures += 1
            continue
        jobs.save(job_id, job)
        altered = missing_quotes(job, raw.text)
        report(f"{job_id}: extracted" + (f", not verbatim: {', '.join(altered)}" if altered else ""))
    return failures
