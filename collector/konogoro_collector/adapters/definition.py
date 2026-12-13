"""Reads docs/schema.md, whose criteria go into the extraction prompt verbatim."""

import re
from pathlib import Path

PROMPT_SECTIONS = ("추출 항목", "분류 기준", "번역 규칙")


def read_sections(path: Path, titles: tuple[str, ...] = PROMPT_SECTIONS) -> str:
    """The named level-2 sections, in document order, headings included."""
    sections = re.split(r"(?m)^(?=## )", path.read_text(encoding="utf-8"))
    by_title = {section.splitlines()[0].removeprefix("## ").strip(): section for section in sections}
    missing = [title for title in titles if title not in by_title]
    if missing:
        raise ValueError(f"{path} has no section named {missing}")
    return "\n".join(by_title[title].rstrip() + "\n" for title in titles)


def read_subsections(path: Path, titles: tuple[str, ...]) -> str:
    """The named level-3 sections, in the order asked for, headings included."""
    sections = re.split(r"(?m)^(?=#{2,3} )", path.read_text(encoding="utf-8"))
    by_title = {
        section.splitlines()[0].removeprefix("### ").strip(): section
        for section in sections
        if section.startswith("### ")
    }
    missing = [title for title in titles if title not in by_title]
    if missing:
        raise ValueError(f"{path} has no subsection named {missing}")
    return "\n".join(by_title[title].rstrip() + "\n" for title in titles)
