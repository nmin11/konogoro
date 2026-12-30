import httpx
import pytest

from konogoro_collector.adapters.http import (
    USER_AGENT,
    DisallowedError,
    FetchError,
    GoneError,
    PoliteClient,
)


def make_client(handler):
    sleeps = []
    client = PoliteClient(
        transport=httpx.MockTransport(handler), sleep=sleeps.append, clock=lambda: 0.0
    )
    return client, sleeps


def test_obeys_robots_and_identifies_itself():
    seen = []

    def handler(request):
        seen.append(request)
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nDisallow: /private/")
        return httpx.Response(200, text="ok")

    client, _ = make_client(handler)
    assert client.get("https://example.com/jobs") == "ok"
    with pytest.raises(DisallowedError):
        client.get("https://example.com/private/page")
    assert [request.url.path for request in seen] == ["/robots.txt", "/jobs"]
    assert all(request.headers["User-Agent"] == USER_AGENT for request in seen)


def test_treats_missing_robots_as_allowed():
    def handler(request):
        status = 404 if request.url.path == "/robots.txt" else 200
        return httpx.Response(status, text="ok")

    client, _ = make_client(handler)
    assert client.get("https://example.com/jobs") == "ok"


def test_refuses_when_robots_is_broken():
    client, _ = make_client(lambda request: httpx.Response(503))
    with pytest.raises(DisallowedError):
        client.get("https://example.com/jobs")


def test_asks_a_host_that_is_down_for_robots_only_once():
    # A source in maintenance answers 503 to everything, robots.txt included.
    seen = []

    def handler(request):
        seen.append(request.url.path)
        return httpx.Response(503)

    client, sleeps = make_client(handler)
    with pytest.raises(DisallowedError, match="returned 503"):
        client.get("https://example.com/jobs/1")
    asked, waited = len(seen), len(sleeps)

    with pytest.raises(DisallowedError, match="returned 503"):
        client.get("https://example.com/jobs/2")
    assert set(seen) == {"/robots.txt"}
    assert (len(seen), len(sleeps)) == (asked, waited)


def test_waits_between_requests_to_one_host():
    client, sleeps = make_client(lambda request: httpx.Response(404))
    with pytest.raises(FetchError):
        client.get("https://example.com/a")
    # robots.txt then the page: one wait of the full interval in between.
    assert sleeps == [1.5]


def test_tells_a_missing_page_from_a_refused_one():
    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="")
        return httpx.Response(404 if request.url.path == "/gone" else 403)

    client, _ = make_client(handler)
    with pytest.raises(GoneError):
        client.get("https://example.com/gone")
    with pytest.raises(FetchError) as refused:
        client.get("https://example.com/refused")
    assert not isinstance(refused.value, GoneError)


def test_retries_then_reports_a_server_error():
    def handler(request):
        status = 404 if request.url.path == "/robots.txt" else 503
        return httpx.Response(status)

    client, sleeps = make_client(handler)
    with pytest.raises(FetchError):
        client.get("https://example.com/a")
    assert 5 in sleeps and 15 in sleeps


def test_unpacks_a_sitemap_served_as_a_gzip_file():
    import gzip

    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(403)
        return httpx.Response(200, content=gzip.compress("<urlset>求人</urlset>".encode()))

    client, _ = make_client(handler)
    assert client.get("https://example.com/sitemap.xml.gz") == "<urlset>求人</urlset>"


def test_threads_asking_one_host_keep_the_interval():
    import threading
    import time

    times = []

    def handler(request):
        times.append(time.monotonic())
        return httpx.Response(200, text="ok")

    client = PoliteClient(min_interval=0.1, transport=httpx.MockTransport(handler))
    threads = [
        threading.Thread(target=lambda: [client.get("https://example.com/a") for _ in range(3)])
        for _ in range(3)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    gaps = [later - earlier for earlier, later in zip(times, times[1:])]
    assert len(times) >= 10
    # Sent a moment after its turn was taken, so allow for a late start.
    assert min(gaps) >= 0.05


def test_waits_as_long_as_robots_asks():
    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nDisallow: /api/\nCrawl-delay: 5")
        return httpx.Response(200, text="ok")

    client, sleeps = make_client(handler)
    client.get("https://example.com/a")
    client.get("https://example.com/b")
    assert sleeps == [5.0, 5.0]
