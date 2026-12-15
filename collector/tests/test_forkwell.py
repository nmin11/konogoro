"""Forkwell's sitemap keeps every posting ever put up,
so the posting's own record decides whether it is collected.
Records here are hand-written in the shape Forkwell serves;
real postings are never committed."""

import json
from datetime import datetime, timezone

import pytest

from konogoro_collector.adapters.files import FileRawStore
from konogoro_collector.core.collect import collect
from konogoro_collector.core.models import Target
from konogoro_collector.core.ports import NotWanted, SourceError
from konogoro_collector.sources import forkwell

SITEMAP = """<urlset>
<url><loc>https://jobs.forkwell.com/t/php</loc><lastmod>2026-12-09T16:39:21+09:00</lastmod></url>
<url><loc>https://jobs.forkwell.com/acme/jobs/171</loc><lastmod>2026-12-09T16:39:21+09:00</lastmod></url>
<url><loc>https://jobs.forkwell.com/acme/jobs/36500</loc></url>
<url><loc>https://jobs.forkwell.com/beta.inc/jobs/36501</loc></url>
<url><loc>https://jobs.forkwell.com/gamma/jobs/36502</loc></url>
</urlset>"""

# 2026-09-09 10:07 in Japan
PUBLISHED = 1788916054


def record(state="published", published=PUBLISHED, company="株式会社アクメ", required="・Goの経験3年以上") -> str:
    return json.dumps(
        {
            "id": 36500,
            "state": state,
            "closed_at": 0,
            "company": {"name": company, "article": {"title": "MISSION", "body": "会社の紹介"}},
            "title": "バックエンド  エンジニアを募集",
            "published_at": published,
            "updated_at": published + 86400 * 30,
            "profession": {"name": "バックエンドエンジニア"},
            "employment_types": ["正社員"],
            "base_salaries": [{"unit": "year", "min_value": 600, "max_value": 900}],
            "prefecture_name": "東京",
            "job_tags": [{"name": "一部リモート可"}, {"name": "自社サービスを開発"}],
            "skilltags": [{"id": 1, "translated_name": "Go"}],
            "technology": {
                "practical_skilltags": {
                    "言語": [{"id": 1, "name": "go", "real_name": "go"}],
                    "その他": [{"id": 2, "name": "mackerel", "real_name": None}],
                },
                "not_practical_skilltags": {},
            },
            "service_and_product": "APIの開発\r\n運用",
            "required_experience_and_skills": required,
            "preferred_experience_and_skills": None,
            "working_condition": "フレックスタイム制",
            "insurance": "社会保険完備",
            "job_environment_categories": [
                {"name": "技術カルチャー", "environments": [{"name": "英語でコミュニケーションとる機会が社内にある"}]},
                {"name": "テストの実施度", "environments": []},
            ],
        },
        ensure_ascii=False,
    )


def test_a_posting_keeps_every_part_of_the_record_and_names_its_employer():
    posting = forkwell.parse_posting(record(), "2026-09-01")
    assert (posting.title, posting.company, posting.posted_at) == (
        "バックエンド エンジニアを募集",
        "株式会社アクメ",
        "2026-09-09",
    )
    assert posting.text == (
        "# バックエンド エンジニアを募集\n\n"
        "## 会社名\n\n株式会社アクメ\n\n"
        "## 職種\n\nバックエンドエンジニア\n\n"
        "## 雇用形態\n\n正社員\n\n"
        "## 想定年収\n\n年収 600万円〜900万円\n\n"
        "## 勤務地\n\n東京\n\n"
        "## 特徴\n\n一部リモート可 / 自社サービスを開発\n\n"
        "## 現場で使われている技術\n\n- 言語: Go\n- その他: mackerel\n\n"
        "## 仕事概要\n\nAPIの開発\n運用\n\n"
        "## 必須の経験・スキル\n\n・Goの経験3年以上\n\n"
        "## 勤務時間・休日休暇\n\nフレックスタイム制\n\n"
        "## 社会保険・福利厚生など\n\n社会保険完備\n\n"
        "## 開発環境\n\n### 技術カルチャー\n\n- 英語でコミュニケーションとる機会が社内にある\n"
    )


def test_a_closed_posting_and_one_published_before_the_period_are_not_wanted():
    """The first published day counts: an edit moves updated_at, not published_at."""
    with pytest.raises(NotWanted):
        forkwell.parse_posting(record(state="closed"), "2026-09-01")
    with pytest.raises(NotWanted):
        forkwell.parse_posting(record(published=PUBLISHED - 86400 * 10), "2026-09-01")
    with pytest.raises(SourceError):
        forkwell.parse_posting("<html>Just a moment...</html>", "2026-09-01")


class Pages:
    def __init__(self, pages):
        self.pages = pages
        self.requested = []

    def get(self, url):
        self.requested.append(url)
        return self.pages[url]


def test_old_ids_are_never_opened_and_a_posting_that_closes_is_recorded_as_closed(tmp_path):
    api = "https://jobs.forkwell.com/api/v1/jobs"
    pages = Pages(
        {
            forkwell.SITEMAP_URL: SITEMAP,
            f"{api}/36500": record(),
            f"{api}/36501": record(state="closed", company="株式会社ベータ"),
            f"{api}/36502": record(company="株式会社ガンマ"),
        }
    )
    target = Target("Forkwell", "forkwell", {"since": "2026-09-01", "min_id": 36400})
    lines = []

    def run(day):
        store = FileRawStore(tmp_path, clock=lambda: datetime(2026, 12, day, tzinfo=timezone.utc))
        return collect([target], {"forkwell": forkwell.ForkwellSource(pages)}, store, report=lines.append)

    assert run(10) == 0
    assert lines[-1] == "Forkwell: listed 3; left out 1, new 2"
    assert f"{api}/171" not in pages.requested
    raws = {raw.source_id: raw for raw in FileRawStore(tmp_path).read_all("forkwell")}
    assert {source_id: (raw.company, raw.url) for source_id, raw in raws.items()} == {
        "36500": ("株式会社アクメ", "https://jobs.forkwell.com/acme/jobs/36500"),
        "36502": ("株式会社ガンマ", "https://jobs.forkwell.com/gamma/jobs/36502"),
    }

    pages.pages[f"{api}/36502"] = record(state="closed", company="株式会社ガンマ")
    for day in (11, 12, 13):
        assert run(day) == 0
    raws = {raw.source_id: raw for raw in FileRawStore(tmp_path).read_all("forkwell")}
    assert raws["36502"].closed_at == "2026-12-11"
    assert raws["36500"].closed_at is None
