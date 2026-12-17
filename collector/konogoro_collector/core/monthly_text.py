"""The written part of a monthly report: its title, summary and a note per section.

The numbers are counted on every run; the text is written once a month,
drafted by a model from those numbers and checked by a person,
and kept in the data repository. A month without text is not published.
"""

from collections.abc import Mapping
from typing import Any

from .monthly import ROLE_GROUPS

SUMMARY_LINES = 3
NOTES = ("scale", "language", "pay", "engagement")

_TEXT = {"type": "string"}

TEXT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["title", "lead", "summary", "notes"],
    "properties": {
        "title": _TEXT,
        "lead": _TEXT,
        "summary": {"type": "array", "items": _TEXT, "minItems": SUMMARY_LINES, "maxItems": SUMMARY_LINES},
        "notes": {
            "type": "object",
            "additionalProperties": False,
            "required": [*NOTES, "stack"],
            "properties": {
                **{note: _TEXT for note in NOTES},
                "stack": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": list(ROLE_GROUPS),
                    "properties": {group: _TEXT for group in ROLE_GROUPS},
                },
            },
        },
    },
}

WRITER_PROMPT = """\
You write the text of a monthly report on software engineering job postings in Japan,
for Korean developers preparing to work there. The reader sees your text next to charts
of the same numbers, so say what the numbers mean for them, not the numbers again.

You are given one month's counts as JSON:
- new_count / previous_new_count: postings that went up this month and the month before.
- roles, stacks, experience, salary, engagement, companies: counted over this month's new postings.
  "previous" is the same count for the month before. Salary is yearly, in units of 10,000 yen.
  A stack count includes technologies offered as either-or alternatives.
  engagement: in_house is the company's own product, contracted is contract development,
  onsite is work placed at a client (SES, dispatch).
- language and sources: counted over every posting open when the month ended.
  unstated_ja is a posting written in Japanese that states no level: in practice it needs Japanese.
- open_count: postings open when the month ended.

Rules:
- Write in Korean, in 합니다체, in short plain sentences. No exclamation marks, no sales tone.
- State only what the counts show. Give no causes and no forecasts.
- Give no advice: no sentence that tells the reader what to do, check or prefer
  (…하는 것이 좋습니다, …해야 합니다, …확인하세요).
- Compare with the month before through shares, not raw counts, when the totals differ much.
- When previous_partial is true the month before is undercounted:
  do not call a change in the number of postings growth or decline, and say so once in the scale note.
- A group with fewer than 10 postings moves with one or two companies: say so, or leave its note empty.
- Keep technology and company names as given; drop 株式会社 from company names.
- One source holding most postings sways every share: mention it where it matters.
- Name the sources as Green, Forkwell and Japan Dev; company_pages is 기업 채용 페이지.

Fields:
- title: one headline stating the month's most notable fact, at most 40 characters, no period.
- lead: two or three sentences that expand the title.
- summary: exactly three sentences, the three things to remember.
- notes.scale, notes.language, notes.pay, notes.engagement: one to three sentences each.
- notes.stack: one or two sentences per role; an empty string when there is nothing to say.
"""


def text_errors(text: Mapping[str, Any]) -> list[str]:
    """What keeps a month's text from being published, empty when it can be."""
    errors = [f"{field} is empty" for field in ("title", "lead") if not _filled(text.get(field))]
    summary = text.get("summary")
    if not isinstance(summary, list) or len(summary) != SUMMARY_LINES or not all(map(_filled, summary)):
        errors.append(f"summary is not {SUMMARY_LINES} sentences")
    notes = text.get("notes")
    if not isinstance(notes, Mapping):
        return [*errors, "notes are missing"]
    errors += [f"notes.{note} is empty" for note in NOTES if not _filled(notes.get(note))]
    stack = notes.get("stack")
    if not isinstance(stack, Mapping) or not all(isinstance(stack.get(g), str) for g in ROLE_GROUPS):
        errors.append("notes.stack does not cover every role")
    return errors


def _filled(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())
