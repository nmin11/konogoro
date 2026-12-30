"""HTTP client that follows the collection rules in CLAUDE.md.

- obeys robots.txt
- waits between requests to the same host, longer when robots.txt asks for it
- identifies itself with the service name and a contact

One client is shared by the threads that read different sources.
"""

import gzip
import threading
import time
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import httpx

from ..core.ports import Gone, SourceError

ROBOTS_TOKEN = "konogoro"
USER_AGENT = f"{ROBOTS_TOKEN}/0.1 (+https://konogoro.com)"

# The rule is at most one request per second per source; stay well under it.
MIN_INTERVAL_SECONDS = 1.5
RETRY_WAITS_SECONDS = (5, 15)
RETRYABLE_STATUS = {429, 500, 502, 503, 504}
GONE_STATUS = {404, 410}
GZIP_MAGIC = b"\x1f\x8b"


class DisallowedError(SourceError):
    """robots.txt forbids the URL, or could not be read."""


class FetchError(SourceError):
    """The request failed or the server answered with an error."""


class GoneError(FetchError, Gone):
    """The server says the page does not exist."""


class PoliteClient:
    def __init__(
        self,
        min_interval: float = MIN_INTERVAL_SECONDS,
        transport: httpx.BaseTransport | None = None,
        sleep=time.sleep,
        clock=time.monotonic,
    ):
        self._http = httpx.Client(
            headers={"User-Agent": USER_AGENT},
            timeout=30,
            follow_redirects=True,
            transport=transport,
        )
        self._min_interval = min_interval
        self._sleep = sleep
        self._clock = clock
        self._last_request: dict[str, float] = {}
        self._turns: dict[str, threading.Lock] = {}
        self._robots: dict[str, RobotFileParser] = {}
        self._robots_refusals: dict[str, str] = {}
        self._crawl_delays: dict[str, float] = {}

    def close(self) -> None:
        self._http.close()

    def get(self, url: str) -> str:
        """Fetch a page as text. Raises DisallowedError or FetchError (GoneError for a missing page)."""
        if not self._robots_for(url).can_fetch(ROBOTS_TOKEN, url):
            raise DisallowedError(f"disallowed by robots.txt: {url}")
        try:
            response = self._request(url)
            response.raise_for_status()
        except httpx.HTTPStatusError as error:
            kind = GoneError if error.response.status_code in GONE_STATUS else FetchError
            raise kind(f"{url}: {error}") from error
        except httpx.HTTPError as error:
            raise FetchError(f"{url}: {error}") from error
        if response.content[:2] == GZIP_MAGIC:
            try:
                return gzip.decompress(response.content).decode("utf-8")
            except (OSError, EOFError, UnicodeDecodeError) as error:
                raise FetchError(f"{url}: {error}") from error
        return response.text

    def _robots_for(self, url: str) -> RobotFileParser:
        """The host's rules, asked for once per run whether or not the answer came.

        A host that is down stays down for the rest of the run,
        and asking again for every page would spend the retries on each one.
        """
        parts = urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        if origin in self._robots_refusals:
            raise DisallowedError(self._robots_refusals[origin])
        if origin not in self._robots:
            try:
                parser = self._read_robots(f"{origin}/robots.txt")
            except DisallowedError as error:
                self._robots_refusals[origin] = str(error)
                raise
            self._robots[origin] = parser
            if delay := parser.crawl_delay(ROBOTS_TOKEN):
                self._crawl_delays[parts.netloc] = float(delay)
        return self._robots[origin]

    def _read_robots(self, robots_url: str) -> RobotFileParser:
        try:
            response = self._request(robots_url)
        except httpx.HTTPError as error:
            raise DisallowedError(f"robots.txt unreachable: {robots_url}") from error

        parser = RobotFileParser(robots_url)
        if response.is_success:
            parser.parse(response.text.splitlines())
        elif response.is_client_error:
            # No robots.txt means no restrictions (RFC 9309).
            parser.parse([])
        else:
            raise DisallowedError(f"robots.txt returned {response.status_code}: {robots_url}")
        return parser

    def _request(self, url: str) -> httpx.Response:
        host = urlsplit(url).netloc
        for wait in (*RETRY_WAITS_SECONDS, None):
            self._wait_for_turn(host)
            try:
                response = self._http.get(url)
            except httpx.TransportError:
                if wait is None:
                    raise
            else:
                if response.status_code not in RETRYABLE_STATUS or wait is None:
                    return response
            self._sleep(wait)
        raise AssertionError("unreachable")

    def _wait_for_turn(self, host: str) -> None:
        # Threads asking the same host line up here, so the interval holds between them too.
        with self._turns.setdefault(host, threading.Lock()):
            last = self._last_request.get(host)
            if last is not None:
                interval = max(self._min_interval, self._crawl_delays.get(host, 0))
                remaining = interval - (self._clock() - last)
                if remaining > 0:
                    self._sleep(remaining)
            self._last_request[host] = self._clock()
