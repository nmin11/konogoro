"""Bring jobs of the previous schema version up to the current one without extracting them again.

A new schema version that only adds fields leaves every other value as it was.
Asking for the new fields alone, with only their criteria,
costs about an eighth of a full extraction and keeps the translation.
"""

from collections.abc import Callable, Iterable
from typing import Any

from .extract import SCHEMA_VERSION, job_id_for, missing_quotes
from .models import RawPosting
from .ports import ExtractionError, Extractor, JobStore, JobValidator

# What schema 8 added, and the sections of docs/schema.md that define it.
ADDED_FIELDS = ("engagement", "engagement_source_text")
ADDED_SECTIONS = ("근거 문장", "사업 형태")

# Not published, so not worth asking about.
UNASKED_ROLE = "not_engineering"
UNASKED_VALUES = {"engagement": "unknown", "engagement_source_text": []}


def backfill_jobs(
    raws: Iterable[RawPosting],
    extractor: Extractor,
    jobs: JobStore,
    validator: JobValidator,
    report: Callable[[str], None] = print,
    limit: int | None = None,
    ask_all: Callable[[Callable[[Any], Any], Iterable[Any]], Iterable[Any]] = map,
) -> int:
    """Returns the number of failures.
    extractor answers with the added fields alone.
    Only a job of the previous version whose text has not changed since is filled in:
    one never extracted or extracted from an earlier text is left to extract,
    which asks for every field.
    limit stops the run after that many jobs were tried; running again takes the next ones.
    ask_all is map, or something that keeps its order and asks about several postings at a time."""
    pending: list[tuple[RawPosting, dict[str, Any]]] = []
    for raw in raws:
        job_id = job_id_for(raw)
        job = jobs.load(job_id)
        if job is None:
            report(f"{job_id}: not extracted yet, left to extract")
        elif job.get("schema_version") == SCHEMA_VERSION:
            report(f"{job_id}: up to date")
        elif job.get("schema_version") != SCHEMA_VERSION - 1:
            report(f"{job_id}: schema {job.get('schema_version')}, left to extract")
        elif all(source.get("raw_sha256") != raw.raw_sha256 for source in job.get("sources", [])):
            report(f"{job_id}: text changed, left to extract")
        elif limit is None or len(pending) < limit:
            pending.append((raw, job))

    def ask(item: tuple[RawPosting, dict[str, Any]]) -> dict[str, Any] | ExtractionError:
        raw, job = item
        if job["extracted"].get("role") == UNASKED_ROLE:
            return dict(UNASKED_VALUES)
        try:
            return extractor.extract(raw.text)["extracted"]
        except ExtractionError as error:
            return error

    failures = 0
    for (raw, job), answer in zip(pending, ask_all(ask, pending)):
        job_id = job_id_for(raw)
        if isinstance(answer, ExtractionError):
            report(f"{job_id}: failed: {answer}")
            failures += 1
            continue
        filled = {
            **job,
            "schema_version": SCHEMA_VERSION,
            "extracted": {**job["extracted"], **{field: answer.get(field) for field in ADDED_FIELDS}},
        }
        if errors := validator.errors(filled):
            report(f"{job_id}: invalid: {'; '.join(errors[:3])}")
            failures += 1
            continue
        jobs.save(job_id, filled)
        line = f"{job_id}: filled in, {filled['extracted'][ADDED_FIELDS[0]]}"
        if altered := missing_quotes(filled, raw.text):
            line += f", not verbatim: {', '.join(altered)}"
        report(line)
    return failures
