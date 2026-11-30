"""What the core needs from the outside world.

Nothing under core/ may import an HTTP client, an HTML parser,
an API SDK or touch the file system.
Those live in sources/ and adapters/.
"""

from typing import Any, Protocol

from .models import Posting, PostingRef, RawPosting, SaveStatus, Target


class SourceError(Exception):
    """A page could not be fetched, was disallowed, or was not understood."""


class Fetcher(Protocol):
    def get(self, url: str) -> str:
        """Return the page text, following the collection rules.
        Raises SourceError."""


class Source(Protocol):
    """One recruiting site. Raises SourceError from both methods."""

    name: str

    def list_postings(self, target: Target) -> list[PostingRef]: ...

    def fetch_posting(self, ref: PostingRef) -> Posting: ...


class RawStore(Protocol):
    def save(self, source: str, ref: PostingRef, company: str, posting: Posting) -> SaveStatus: ...

    def flush(self) -> None: ...


class RawReader(Protocol):
    def read_all(self, source: str) -> list[RawPosting]: ...


class ExtractionError(Exception):
    """The model gave no usable answer for a posting."""


class Extractor(Protocol):
    def extract(self, text: str) -> dict[str, Any]:
        """Return {"extracted": ..., "translation": ..., "model": ...} for one raw text.
        Raises ExtractionError."""


class JobStore(Protocol):
    def load(self, job_id: str) -> dict[str, Any] | None: ...

    def save(self, job_id: str, job: dict[str, Any]) -> None: ...


class JobValidator(Protocol):
    def errors(self, job: dict[str, Any]) -> list[str]:
        """Violations of schema/job.schema.json, empty when valid."""
