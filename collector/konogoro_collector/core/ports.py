"""What the core needs from the outside world.

Nothing under core/ may import an HTTP client, an HTML parser,
an API SDK or touch the file system.
Those live in sources/ and adapters/.
"""

from collections.abc import Collection, Sequence
from typing import Any, Protocol

from .models import Article, Change, Posting, PostingRef, RawPosting, SaveStatus, Target


class SourceError(Exception):
    """A page could not be fetched, was disallowed, or was not understood."""


class Gone(SourceError):
    """The page is no longer there. For a list that is a failure like any other;
    for a posting still on a list it means the posting has closed."""


class NotWanted(Exception):
    """A posting on the list turned out to be outside what is collected,
    which only its own page could tell. It is remembered and not fetched again."""


class Fetcher(Protocol):
    def get(self, url: str) -> str:
        """Return the page text, following the collection rules.
        Raises SourceError, and Gone when the page no longer exists."""


class Source(Protocol):
    """One recruiting site. Raises SourceError from both methods."""

    name: str

    def scope(self, target: Target) -> str:
        """Everything that decides which of the company's postings are collected.
        A different string means postings may turn up that were open all along."""

    def list_postings(self, target: Target) -> list[PostingRef]:
        """A Listing when the list shows postings that are not collected,
        so that an empty result is not mistaken for a list that could not be read."""

    def fetch_posting(self, ref: PostingRef) -> Posting:
        """Raises NotWanted for a posting that is listed but not collected,
        and Gone for one whose page no longer exists."""


class RawStore(Protocol):
    def save(self, source: str, ref: PostingRef, company: str, posting: Posting) -> SaveStatus:
        """company is the target the posting was listed under;
        a job board's posting names its own employer."""

    def leave_out(self, source: str, company: str, ref: PostingRef, gone: bool = False) -> None:
        """Remember a listed posting that is not collected:
        outside the company's scope as announced, or with gone, its page missing."""

    def left_out(self, source: str, company: str) -> Collection[str]:
        """The ids of the postings remembered as not collected and not to be opened today.
        One judged under another scope of the company is to be judged again,
        and a missing page is asked for again after a while."""

    def is_recent(self, source: str, ref: PostingRef, days: int) -> bool:
        """Whether the posting is open on record and was fetched within the last days.
        Postings fetched on one day come due on different days."""

    def open_scope(self, source: str, company: str, scope: str) -> None:
        """Announce the scope of this run.
        Until it is settled, postings saved for the first time are marked as baseline."""

    def settle_scope(self, source: str, company: str) -> None:
        """The announced scope was read completely; later new postings are really new."""

    def has_open(self, source: str, company: str) -> bool:
        """Whether any posting of the company is on record as not closed."""

    def record_listing(self, source: str, company: str, listed_ids: Collection[str]) -> list[str]:
        """Note which of the company's postings were on today's complete list.
        Returns the ids of postings that have now been missing long enough to count as closed."""

    def flush(self) -> None: ...


class RawReader(Protocol):
    def read_all(self, source: str) -> list[RawPosting]: ...


class ExtractionError(Exception):
    """The model gave no usable answer for a posting."""


class Extractor(Protocol):
    def extract(self, text: str, translate: bool = True) -> dict[str, Any]:
        """Return {"extracted": ..., "translation": ..., "model": ...} for one raw text.
        Without translate the translation is None and the model is not asked for one.
        Raises ExtractionError."""


class JobStore(Protocol):
    def load(self, job_id: str) -> dict[str, Any] | None: ...

    def save(self, job_id: str, job: dict[str, Any]) -> None: ...

    def ids(self) -> list[str]:
        """Every stored job, in a stable order."""


class ChangeLog(Protocol):
    def add(self, changes: Sequence[Change]) -> None:
        """Keep the changes for good; extracting the job again must not lose them."""


class PublishedStore(Protocol):
    def replace(
        self,
        index: list[dict[str, Any]],
        details: dict[str, dict[str, Any]],
        weekly: list[dict[str, Any]],
        monthly: list[dict[str, Any]],
    ) -> None:
        """Make the published set exactly this:
        the list, one record per job id,
        one weekly report per starting day and one monthly report per month.
        Records and reports published earlier and not given are removed."""


class JobValidator(Protocol):
    def errors(self, job: dict[str, Any]) -> list[str]:
        """Violations of schema/job.schema.json, empty when valid."""


class ArticleList(Protocol):
    """A site that ranks what developers are reading, whoever wrote it."""

    name: str

    def list_articles(self) -> list[Article]:
        """The articles on the lists today, once per list an article is on.
        Raises SourceError."""


class ArticleStore(Protocol):
    def record(self, articles: Sequence[Article]) -> int:
        """Keep the articles with today's bookmark counts.
        Returns how many were not on record before."""

    def flush(self) -> None: ...
