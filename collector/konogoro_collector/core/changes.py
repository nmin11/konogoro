"""Changes to a posting's pay and Japanese requirement (docs/schema.md, 변경 추적).

Only these are followed.
Any other field can read differently on a second extraction with nothing behind it.
"""

from collections.abc import Iterable, Mapping
from typing import Any

from .models import Change

FIELDS = {
    "salary": ("salary_min", "salary_max", "salary_monthly_min", "salary_monthly_max"),
    "japanese": ("japanese_level", "jlpt_min"),
}


def field_changes(
    job_id: str, old: Mapping[str, Any], new: Mapping[str, Any], date: str
) -> list[Change]:
    """Followed fields whose value differs between two extractions of a posting.
    The Japanese requirement counts only when the sentences it is read from differ too:
    the level is a judgment, and the same sentences can be judged differently."""
    kinds = ["salary"]
    if sorted(old.get("japanese_source_text") or []) != sorted(
        new.get("japanese_source_text") or []
    ):
        kinds.append("japanese")
    return [
        Change(job_id, date, field, old[field], new[field])
        for kind in kinds
        for field in FIELDS[kind]
        if field in old and old[field] != new[field]
    ]


def change_events(extracted: Mapping[str, Any], changes: Iterable[Change]) -> list[dict[str, Any]]:
    """The recorded changes of one posting as events, oldest first.
    An event is all of one kind's changes on one day, with every field of the kind before and after,
    so a range can be shown whole when only one end of it moved.
    The values are found by walking back from what the posting says now."""
    events = []
    for kind, fields in FIELDS.items():
        by_date: dict[str, list[Change]] = {}
        for change in changes:
            if change.field in fields:
                by_date.setdefault(change.date, []).append(change)
        after = {field: extracted[field] for field in fields}
        for date in sorted(by_date, reverse=True):
            before = after | {change.field: change.old for change in by_date[date]}
            events.append({"date": date, "kind": kind, "before": before, "after": after})
            after = before
    return sorted(events, key=lambda event: (event["date"], event["kind"]))
