"""Touching up jobs after extraction, from a naming table kept by hand.

The model is asked to spell names as the tech dictionary does,
but it still writes a variant now and then, and it cannot know
which hiring entities turned out to be divisions rather than companies.
Applying the table twice changes nothing.
"""

from collections.abc import Callable, Iterable
from typing import Any

from .models import Aliases
from .ports import JobStore

SOURCE_LABELS = ("원문", "原文")
LABELLED_LINES = ("required_ko", "preferred_ko", "persona_ko")


def unify(names: Iterable[str], aliases: dict[str, str]) -> list[str]:
    """Names in the table's spelling, each once, in the order first met."""
    unified: list[str] = []
    for name in names:
        name = aliases.get(name, name)
        if name not in unified:
            unified.append(name)
    return unified


def strip_source_label(line: str) -> str:
    """"(원문: 設計)" becomes "(設計)": the quoted phrase stays, its label goes."""
    for label in SOURCE_LABELS:
        start = 0
        while (at := line.find("(" + label, start)) != -1:
            rest = line[at + 1 + len(label) :].lstrip()
            if rest[:1] in (":", "："):
                line = line[: at + 1] + rest[1:].lstrip()
            start = at + 1
    return line


def tidy_job(job: dict[str, Any], aliases: Aliases) -> bool:
    """Rewrites the job in place and says whether anything changed."""
    extracted, translation = job["extracted"], job["translation"]
    entity = extracted["hiring_entity"]
    after: dict[str, Any] = {
        "stack_required": unify(extracted["stack_required"], aliases.stack),
        "stack_preferred": unify(extracted["stack_preferred"], aliases.stack),
        "stack_any_of": [unify(group, aliases.stack) for group in extracted["stack_any_of"]],
        # An empty name in the table means a division or a team, not a company.
        "hiring_entity": aliases.entity.get(entity, entity) or None,
    }
    lines = {
        key: [strip_source_label(line) for line in translation[key]]
        for key in LABELLED_LINES
        if translation.get(key)
    }
    changed = any(extracted[key] != value for key, value in after.items()) or any(
        translation[key] != value for key, value in lines.items()
    )
    extracted.update(after)
    translation.update(lines)
    return changed


def tidy_jobs(jobs: JobStore, aliases: Aliases, report: Callable[[str], None] = print) -> int:
    """Returns how many jobs were rewritten."""
    changed = 0
    for job_id in jobs.ids():
        job = jobs.load(job_id)
        if job is not None and tidy_job(job, aliases):
            jobs.save(job_id, job)
            changed += 1
    report(f"tidied {changed} jobs")
    return changed
