"""Green is a job board: one list for every company, and a posting's own page
says whether it is collected. Pages here are hand-written in the shape Green serves;
real postings are never committed."""

import json
from datetime import datetime, timezone

import pytest

from konogoro_collector.adapters.files import FileRawStore
from konogoro_collector.core.collect import collect
from konogoro_collector.core.models import Target
from konogoro_collector.core.ports import NotWanted, SourceError
from konogoro_collector.sources import green

SITEMAP = """<urlset>
<url><loc>https://www.green-japan.com/company/7/job/100</loc></url>
<url><loc>https://www.green-japan.com/company/7/job/300</loc></url>
<url><loc>https://www.green-japan.com/company/8/job/301</loc></url>
<url><loc>https://www.green-japan.com/company/9/job/302</loc></url>
</urlset>"""

# 2026-08-21 13:03 UTC
RENEWED = 1787317385


def page(name="バックエンド  エンジニア", category=190, renewed=RENEWED, company="株式会社アクメ") -> str:
    data = {
        "props": {
            "pageProps": {
                "jobOffer": {
                    "id": 300,
                    "name": name,
                    "title": "【フルリモート】自社SaaSの開発",
                    "detail": "APIの開発\r\n運用",
                    "qualification": "・Goの経験3年以上\r\n・日本語ビジネスレベル",
                    "process": "書類選考→面接2回",
                    "background": "",
                    "minSalary": 600,
                    "maxSalary": 900,
                    "employmentStatusName": "正社員",
                    "areas": [{"id": 13, "name": "東京都"}],
                    "tags": [{"id": 1, "name": "Go"}, {"id": 2, "name": "AWS"}],
                    "features": [{"id": 11, "name": "週に1回以上のリモート"}],
                    "jobTypeCategories": [
                        {"id": category, "name": "c", "jobTypes": [{"id": 1, "name": "バックエンドエンジニア"}]}
                    ],
                    "freeContents": [{"subject": "試用期間", "body": "3か月"}],
                    "renewedAtTimestamp": renewed,
                },
                "client": {"fullName": company},
            }
        }
    }
    return f'<html><script id="__NEXT_DATA__" type="application/json">{json.dumps(data)}</script></html>'


def test_a_posting_keeps_every_part_of_the_page_and_names_its_employer():
    posting = green.parse_posting(page(), frozenset({190}), "2026-07-01")
    assert (posting.title, posting.company, posting.posted_at) == (
        "バックエンド エンジニア",
        "株式会社アクメ",
        "2026-08-21",
    )
    assert posting.text == (
        "# バックエンド エンジニア\n\n"
        "【フルリモート】自社SaaSの開発\n\n"
        "## 会社名\n\n株式会社アクメ\n\n"
        "## 職種\n\nバックエンドエンジニア\n\n"
        "## 雇用形態\n\n正社員\n\n"
        "## 想定年収\n\n600万円〜900万円\n\n"
        "## 勤務地域\n\n東京都\n\n"
        "## スキル\n\nGo / AWS\n\n"
        "## 特徴\n\n週に1回以上のリモート\n\n"
        "## 仕事内容\n\nAPIの開発\n運用\n\n"
        "## 応募資格\n\n・Goの経験3年以上\n・日本語ビジネスレベル\n\n"
        "## 選考プロセス\n\n書類選考→面接2回\n\n"
        "## 試用期間\n\n3か月\n"
    )


def test_postings_outside_the_categories_or_the_period_are_not_wanted():
    with pytest.raises(NotWanted):
        green.parse_posting(page(category=100), frozenset({190}), None)
    # 2026-06-30 14:00 UTC is 23:00 in Japan, the day before the period starts.
    with pytest.raises(NotWanted):
        green.parse_posting(page(renewed=1782828000), frozenset({190}), "2026-07-01")
    with pytest.raises(SourceError):
        green.parse_posting("<html>ログインしてください</html>")


class Pages:
    def __init__(self, pages):
        self.pages = pages
        self.requested = []

    def get(self, url):
        self.requested.append(url)
        return self.pages[url]


def test_a_page_outside_the_scope_is_opened_once_and_never_again(tmp_path):
    """The sitemap has no titles, so 27,000 pages would be opened every day otherwise."""
    base = "https://www.green-japan.com/company"
    pages = Pages(
        {
            green.SITEMAP_URL: SITEMAP,
            f"{base}/7/job/300": page(),
            f"{base}/8/job/301": page(category=100, company="株式会社セールス"),
            f"{base}/9/job/302": page(name="SRE", company="株式会社ベータ"),
        }
    )
    target = Target(
        "Green", "green", {"job_type_categories": [190], "since": "2026-07-01", "min_id": 300}
    )
    lines = []

    def run(day=10):
        store = FileRawStore(tmp_path, clock=lambda: datetime(2026, 12, day, tzinfo=timezone.utc))
        return collect([target], {"green": green.GreenSource(pages)}, store, report=lines.append)

    assert run() == 0
    assert lines[-1] == "Green: listed 3; left out 1, new 2"
    raws = {raw.source_id: raw for raw in FileRawStore(tmp_path).read_all("green")}
    assert {source_id: raw.company for source_id, raw in raws.items()} == {
        "300": "株式会社アクメ",
        "302": "株式会社ベータ",
    }

    pages.requested.clear()
    assert run() == 0
    assert f"{base}/8/job/301" not in pages.requested
    assert lines[-1] == "Green: listed 3; unchanged 2"

    # With a weekly refresh, a posting is fetched again once in seven days.
    weekly = Target("Green", "green", {**target.options, "refresh_every_days": 7})
    fetched = []
    for day in range(11, 18):
        pages.requested.clear()
        store = FileRawStore(tmp_path, clock=lambda: datetime(2026, 12, day, tzinfo=timezone.utc))
        collect([weekly], {"green": green.GreenSource(pages)}, store, report=lines.append)
        fetched += [url for url in pages.requested if url.endswith("/job/300")]
    assert len(fetched) == 1

    # A posting gone from the sitemap closes, though postings carry their own company names.
    pages.pages[green.SITEMAP_URL] = SITEMAP.replace(
        "<url><loc>https://www.green-japan.com/company/9/job/302</loc></url>", ""
    )
    for day in (18, 19, 20):
        run(day)
    closed = {raw.source_id for raw in FileRawStore(tmp_path).read_all("green") if raw.closed_at}
    assert closed == {"302"}
