"""Touching up jobs after extraction, from a naming table kept by hand.

The model is asked to spell names as the tech dictionary does,
but it still writes a variant now and then, and it cannot know
which hiring entities turned out to be divisions rather than companies.
Applying the table twice changes nothing.
"""

from collections.abc import Callable, Iterable, Iterator
from typing import Any

from .models import Aliases
from .ports import JobStore

SOURCE_LABELS = ("원문", "原文")
LABELLED_LINES = ("required_ko", "preferred_ko", "persona_ko")
TITLE_MARKS = str.maketrans("【】・", "[]·")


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


def trailing_group(text: str) -> int | None:
    """Where the bracketed group that ends the text opens, if it ends with one."""
    if text[-1:] not in (")", "）"):
        return None
    depth = 0
    for at in range(len(text) - 1, -1, -1):
        if text[at] in ")）":
            depth += 1
        elif text[at] in "(（":
            depth -= 1
            if depth == 0:
                return at
    return None


def plain(text: str) -> str:
    return "".join(text.translate(TITLE_MARKS).split())


def tidy_title(title: str, title_ja: str) -> str:
    """The Korean half with [] and · for 【】 and ・, then the original exactly as posted.

    The model sometimes leaves the original out or rewrites its marks.
    A title that holds the original elsewhere, or is the original, is left alone.
    """
    quoted = f" ({title_ja})"
    if title.endswith(quoted):
        korean = title[: -len(quoted)]
    elif title_ja in title:
        return title
    else:
        opens = trailing_group(title)
        rewritten = opens is not None and plain(title[opens + 1 : -1]) == plain(title_ja)
        korean = title[:opens].rstrip() if rewritten else title
    return korean.translate(TITLE_MARKS) + quoted


def texts(value: Any) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from texts(item)
    elif isinstance(value, list):
        for item in value:
            yield from texts(item)


def has_bare_kana(text: str) -> bool:
    """Kana outside brackets; a posting may open with ( and close with ）."""
    depth = 0
    for char in text:
        if char in "(（":
            depth += 1
        elif char in ")）":
            depth = max(depth - 1, 0)
        elif depth == 0 and "\u3040" <= char <= "\u30ff":
            return True
    return False


def kana_left(translation: dict[str, Any] | None) -> list[str]:
    """Translated fields that still hold kana outside the bracketed originals."""
    return [
        key
        for key, value in (translation or {}).items()
        if any(has_bare_kana(text) for text in texts(value))
    ]


def tidy_job(job: dict[str, Any], aliases: Aliases) -> bool:
    """Rewrites the job in place and says whether anything changed.
    A job stored without translation has only its names unified."""
    extracted, translation = job["extracted"], job["translation"]
    entity = extracted["hiring_entity"]
    after: dict[str, Any] = {
        "stack_required": unify(extracted["stack_required"], aliases.stack),
        "stack_preferred": unify(extracted["stack_preferred"], aliases.stack),
        "stack_any_of": [unify(group, aliases.stack) for group in extracted["stack_any_of"]],
        # An empty name in the table means a division or a team, not a company.
        "hiring_entity": aliases.entity.get(entity, entity) or None,
    }
    changed = any(extracted[key] != value for key, value in after.items())
    extracted.update(after)
    if translation is None:
        return changed
    lines = {
        key: [strip_source_label(line) for line in translation[key]]
        for key in LABELLED_LINES
        if translation.get(key)
    }
    title = tidy_title(translation["title_ko"], extracted["title_ja"])
    changed = (
        changed
        or any(translation[key] != value for key, value in lines.items())
        or translation["title_ko"] != title
    )
    translation.update(lines, title_ko=title)
    return changed


def tidy_jobs(jobs: JobStore, aliases: Aliases, report: Callable[[str], None] = print) -> int:
    """Returns how many jobs were rewritten."""
    changed = 0
    for job_id in jobs.ids():
        job = jobs.load(job_id)
        if job is None:
            continue
        if tidy_job(job, aliases):
            jobs.save(job_id, job)
            changed += 1
        if left := kana_left(job["translation"]):
            report(f"kana left in {job_id}: {', '.join(left)}")
    report(f"tidied {changed} jobs")
    return changed
