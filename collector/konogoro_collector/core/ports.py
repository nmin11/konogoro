"""What the core needs from the outside world.

Nothing under core/ may import an HTTP client, an HTML parser,
an API SDK or touch the file system.
Those live in sources/ and adapters/.
"""

from typing import Protocol

from .models import Posting, PostingRef, SaveStatus, Target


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
