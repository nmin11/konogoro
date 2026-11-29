from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Literal

SaveStatus = Literal["new", "changed", "unchanged"]


@dataclass(frozen=True)
class Target:
    """One company on one source. options are the source's own settings."""

    company: str
    source: str
    options: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PostingRef:
    """A posting found on a list page."""

    source_id: str
    url: str


@dataclass(frozen=True)
class Posting:
    title: str
    text: str
    posted_at: str | None
