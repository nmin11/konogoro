"""Turn collected raw text into job records (schema/job.schema.json)."""

from collections.abc import Callable, Collection, Iterable
from typing import Any

from .changes import field_changes
from .models import RawPosting
from .ports import ChangeLog, ExtractionError, Extractor, JobStore, JobValidator

SCHEMA_VERSION = 10

# Fields holding passages quoted from the raw text.
QUOTE_FIELDS = (
    "japanese_source_text",
    "english_source_text",
    "overseas_source_text",
    "visa_source_text",
    "tech_screening_source_text",
    "aptitude_source_text",
    "engagement_source_text",
    "fixed_overtime_source_text",
    "bonus_source_text",
    "retirement_source_text",
    "pay_example_source_text",
)


def job_id_for(raw: RawPosting) -> str:
    """Postings are not merged across sources yet, so one raw posting is one job."""
    return f"{raw.source}-{raw.source_id}"


def settle_lone_groups(extracted: dict[str, Any]) -> None:
    """An either-or group left with one technology is no choice: the technology is required.
    It happens when the other names of the group are not technologies of the dictionary."""
    groups = extracted.get("stack_any_of") or []
    lone = [name for group in groups if len(group) == 1 for name in group]
    if not lone:
        return
    required = list(extracted.get("stack_required") or [])
    extracted["stack_required"] = required + [name for name in dict.fromkeys(lone) if name not in required]
    extracted["stack_any_of"] = [group for group in groups if len(group) > 1]


def build_job(raw: RawPosting, output: dict[str, Any], extracted_at: str) -> dict[str, Any]:
    extracted = dict(output["extracted"])
    settle_lone_groups(extracted)
    if raw.posted_at:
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


def text_changed(job: dict[str, Any] | None, raw: RawPosting) -> bool:
    """True when the stored job was extracted from an earlier text of the posting.
    A job of another schema version does not count: its fields may have meant something else."""
    return (
        job is not None
        and job.get("schema_version") == SCHEMA_VERSION
        and not is_current(job, raw)
    )


def extract_jobs(
    raws: Iterable[RawPosting],
    extractor: Extractor,
    jobs: JobStore,
    validator: JobValidator,
    now: Callable[[], str],
    force: bool = False,
    report: Callable[[str], None] = print,
    changes: ChangeLog | None = None,
    facts_only: Collection[str] = (),
    limit: int | None = None,
) -> int:
    """Returns the number of failures.
    Jobs already extracted from the same raw text are skipped unless force is set;
    the day the source gives for the posting is theirs to follow all the same,
    since it can change while the text does not.
    facts_only names the sources whose postings are published without translation:
    theirs is not asked for, and the job is stored with none.
    limit stops the run after that many postings were tried; skipped ones do not count,
    so running again with the same limit takes the next ones.
    When the text of a posting changed, the followed fields that changed with it go to changes;
    extracting the same text again records nothing."""
    failures = tried = 0
    for raw in raws:
        job_id = job_id_for(raw)
        previous = jobs.load(job_id)
        if not force and is_current(previous, raw):
            if raw.posted_at and previous["extracted"].get("posted_at") != raw.posted_at:
                previous["extracted"]["posted_at"] = raw.posted_at
                jobs.save(job_id, previous)
                report(f"{job_id}: up to date, posted_at now {raw.posted_at}")
            else:
                report(f"{job_id}: up to date")
            continue
        if limit is not None and tried >= limit:
            break
        tried += 1
        extracted_at = now()
        try:
            output = extractor.extract(raw.text, translate=raw.source not in facts_only)
            job = build_job(raw, output, extracted_at)
        except ExtractionError as error:
            report(f"{job_id}: failed: {error}")
            failures += 1
            continue
        if errors := validator.errors(job):
            report(f"{job_id}: invalid: {'; '.join(errors[:3])}")
            failures += 1
            continue
        jobs.save(job_id, job)
        line = f"{job_id}: extracted"
        if changes is not None and text_changed(previous, raw):
            found = field_changes(
                job_id, previous["extracted"], job["extracted"], raw.changed_at or extracted_at[:10]
            )
            if found:
                changes.add(found)
                line += f", changed: {', '.join(change.field for change in found)}"
        if altered := missing_quotes(job, raw.text):
            line += f", not verbatim: {', '.join(altered)}"
        report(line)
    return failures
