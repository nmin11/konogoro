from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any, Literal

SaveStatus = Literal["new", "changed", "unchanged", "reopened"]


@dataclass(frozen=True)
class Target:
    """One company on one source, or one job board. options are the source's own settings."""

    company: str
    source: str
    options: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PostingRef:
    """A posting found on a list page."""

    source_id: str
    url: str


class Listing(list[PostingRef]):
    """The postings on a list that are collected,
    and how many more the list showed that are not.
    An empty one that passed some over was read all the same:
    the company has nothing open that is collected."""

    def __init__(self, refs: Iterable[PostingRef] = (), passed_over: int = 0):
        super().__init__(refs)
        self.passed_over = passed_over


@dataclass(frozen=True)
class Posting:
    title: str
    text: str
    posted_at: str | None
    coverage: float | None = None
    company: str | None = None


@dataclass(frozen=True)
class Reopening:
    """A closure that ended: the posting came back on the list."""

    closed_at: str
    reopened_at: str


@dataclass(frozen=True)
class RawPosting:
    """A collected posting as read back from the raw store."""

    source: str
    source_id: str
    company: str
    url: str
    title: str
    posted_at: str | None
    first_seen_at: str
    fetched_at: str
    raw_sha256: str
    text: str
    closed_at: str | None = None
    baseline: bool = False
    changed_at: str | None = None
    reopenings: tuple[Reopening, ...] = ()


@dataclass(frozen=True)
class Change:
    """One extracted field that read differently after the posting's text changed.
    date is the day the text was found changed."""

    job_id: str
    date: str
    field: str
    old: str | int | float
    new: str | int | float


@dataclass(frozen=True)
class StackEntry:
    """One row of docs/stack.csv. A variant names the entry it is stored as."""

    family: str
    name: str
    same_as: str | None = None


@dataclass(frozen=True)
class Aliases:
    """The hand-kept naming table: a spelling met in a job, and the one to store."""

    stack: dict[str, str]
    entity: dict[str, str]


@dataclass(frozen=True)
class Company:
    """One row of docs/companies.csv, limited to what the site shows."""

    name: str
    category: str
    major: bool
    careers_url: str | None
    remote: str | None
    remote_source: str | None


@dataclass(frozen=True)
class Article:
    """An article as a list of widely read ones shows it."""

    url: str
    title: str
    posted_at: str
    bookmarks: int
    category: str
