"""Bring jobs of the previous schema version up to the current one without extracting them again.

A new schema version that adds a few fields leaves every other value as it was.
Asking for those alone, with only their rules,
costs a small part of a full extraction and keeps the rest of the record.
"""

from collections.abc import Callable, Iterable
from typing import Any

from .extract import SCHEMA_VERSION, job_id_for
from .models import RawPosting
from .ports import ExtractionError, Extractor, JobStore, JobValidator

# What schema 10 added to the translation, and the section of docs/schema.md that defines it.
ADDED_TRANSLATION = "pay_ko"
ASKED_SECTIONS = ("보상의 번역",)

# Each part of pay_ko is the Korean of these passages, so the passages are all the model reads.
QUOTED_BY = {
    "fixed_overtime": "fixed_overtime_source_text",
    "bonus": "bonus_source_text",
    "retirement": "retirement_source_text",
    "examples": "pay_example_source_text",
}
# One line per passage; the other parts are one line each.
LISTED_PART = "examples"

# Not published, so not worth asking about.
UNASKED_ROLE = "not_engineering"


def quoted_parts(extracted: dict[str, Any]) -> dict[str, list[str]]:
    """The parts of the pay the posting says something about, with its passages."""
    parts = {part: extracted.get(field) or [] for part, field in QUOTED_BY.items()}
    return {part: passages for part, passages in parts.items() if passages}


def question(parts: dict[str, list[str]]) -> str:
    return "\n".join(
        f"{part}:\n" + "\n".join(f"- {passage}" for passage in passages)
        for part, passages in parts.items()
    )


def settled(parts: dict[str, list[str]], answer: dict[str, Any]) -> dict[str, Any]:
    """The answer, with nothing said about a part that has no passages."""
    return {
        part: answer.get(part) if part in parts else None
        for part in QUOTED_BY
        if part != LISTED_PART
    } | {LISTED_PART: list(answer.get(LISTED_PART) or []) if LISTED_PART in parts else []}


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
    extractor is given the passages in place of the posting, and answers with the added translation alone.
    Only a job of the previous version whose text has not changed since is filled in:
    one never extracted or extracted from an earlier text is left to extract,
    which asks for every field.
    A job without a translation stays without one, and one with no passages is not asked about.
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

    def ask(item: tuple[RawPosting, dict[str, Any]]) -> dict[str, Any] | ExtractionError | None:
        _, job = item
        if job["translation"] is None:
            return None
        asked = job["extracted"].get("role") != UNASKED_ROLE
        parts = quoted_parts(job["extracted"]) if asked else {}
        if not parts:
            return settled({}, {})
        try:
            answer = extractor.extract(question(parts))["translation"][ADDED_TRANSLATION]
        except ExtractionError as error:
            return error
        return settled(parts, answer)

    failures = 0
    for (raw, job), answer in zip(pending, ask_all(ask, pending)):
        job_id = job_id_for(raw)
        if isinstance(answer, ExtractionError):
            report(f"{job_id}: failed: {answer}")
            failures += 1
            continue
        filled = {**job, "schema_version": SCHEMA_VERSION}
        if answer is None:
            line = f"{job_id}: not translated, left as it is"
        else:
            filled["translation"] = {**job["translation"], ADDED_TRANSLATION: answer}
            written = sum(bool(value) for part, value in answer.items() if part != LISTED_PART)
            line = f"{job_id}: filled in, {written + len(answer[LISTED_PART])} lines"
            passages = len(quoted_parts(job["extracted"]).get(LISTED_PART, []))
            if answer[LISTED_PART] and len(answer[LISTED_PART]) != passages:
                line += f", {len(answer[LISTED_PART])} examples for {passages} passages"
        if errors := validator.errors(filled):
            report(f"{job_id}: invalid: {'; '.join(errors[:3])}")
            failures += 1
            continue
        jobs.save(job_id, filled)
        report(line)
    return failures
