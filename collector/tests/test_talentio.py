"""Talentio postings are found through a page that links to them,
and each carries its fields as data for the page's script.
Pages here are hand-written in the shape Talentio serves; real postings are never committed."""

import html
import json

import pytest

from konogoro_collector.core.models import PostingRef, Target
from konogoro_collector.core.ports import NotWanted, SourceError
from konogoro_collector.sources.talentio import TalentioSource

HOME_URL = "https://open.talentio.com/r/1/c/acme/homes/100"
SITE_URL = "https://acme.example/careers/engineer/"
SRE_URL = "https://open.talentio.com/r/1/c/acme/pages/501"
SALES_URL = "https://open.talentio.com/r/1/c/acme/pages/502"


def props(data: dict) -> str:
    return f'<div data-react-class="App" data-react-props="{html.escape(json.dumps(data, ensure_ascii=False))}"></div>'


# A Talentio list page names the postings only inside the data for its script.
HOME = "<html><body>" + props(
    {
        "recruitmentOpenPageHome": {
            "recruitmentPageGroups": [
                {"recruitmentOpenPages": [{"id": 501, "publishedUrl": SRE_URL}, {"id": 502, "publishedUrl": SALES_URL}]},
                {"recruitmentOpenPages": [{"id": 501, "publishedUrl": SRE_URL}]},
            ]
        }
    }
) + "</body></html>"

SITE = f"""<html><body><a href="{SRE_URL}">SRE</a>
<a href="https://open.talentio.com/r/1/c/other/pages/999">Another company</a></body></html>"""


def page(title: str) -> str:
    record = {
        "@type": "JobPosting",
        "title": title,
        "datePosted": "2026-10-05",
        "hiringOrganization": {"@type": "Organization", "name": "アクメ"},
    }
    opening = {
        "name": title,
        "requisitionDetails": [
            {"name": "業務内容", "value": "決済基盤の運用\r\n\r\n#### 開発環境\r\n- Go\r\n- Kubernetes", "selected": True},
            {"name": "応募資格", "value": "- SREの経験3年以上\n- 日本語: ビジネスレベル", "selected": True},
            {"name": "紹介資料", "value": '資料\n<iframe src="https://slides.example/1"></iframe>', "selected": True},
            {"name": "社内メモ", "value": "非公開", "selected": False},
        ],
        "jobDescriptionDetails": [{"name": "給与", "value": "年収 700万円〜1,100万円"}],
        "requisitionCompanyAttributes": [{"name": "設立", "value": "2010年"}],
    }
    return f"""<html><head><script type="application/ld+json">{json.dumps(record, ensure_ascii=False)}</script>
</head><body>{props({"recruitmentOpenPage": opening})}</body></html>"""


class Pages:
    def __init__(self, pages: dict[str, str]):
        self.pages = pages

    def get(self, url: str) -> str:
        return self.pages[url]


def target(*list_urls: str) -> Target:
    return Target(
        "Acme", "talentio", {"slug": "acme", "list_urls": list(list_urls), "title_filter": "engineering"}
    )


def test_keeps_every_field_of_an_engineering_posting_and_leaves_out_other_titles():
    source = TalentioSource(
        Pages({HOME_URL: HOME, SRE_URL: page("SRE  / インフラエンジニア"), SALES_URL: page("法人営業")})
    )

    refs = source.list_postings(target(HOME_URL))

    assert [(ref.source_id, ref.url) for ref in refs] == [("acme-501", SRE_URL), ("acme-502", SALES_URL)]
    posting = source.fetch_posting(refs[0])
    assert posting.posted_at == "2026-10-05"
    assert posting.text == (
        "# SRE / インフラエンジニア\n\n"
        "## 会社名\n\nアクメ\n\n"
        "## 業務内容\n\n決済基盤の運用\n\n#### 開発環境\n- Go\n- Kubernetes\n\n"
        "## 応募資格\n\n- SREの経験3年以上\n- 日本語: ビジネスレベル\n\n"
        "## 紹介資料\n\n資料\n\n"
        "## 給与\n\n年収 700万円〜1,100万円\n"
    )
    with pytest.raises(NotWanted):
        source.fetch_posting(refs[1])


def test_a_company_site_is_a_list_too_and_only_its_own_postings_count():
    source = TalentioSource(Pages({SITE_URL: SITE, HOME_URL: HOME}))
    assert [ref.source_id for ref in source.list_postings(target(SITE_URL))] == ["acme-501"]
    assert [ref.source_id for ref in source.list_postings(target(SITE_URL, HOME_URL))] == [
        "acme-501",
        "acme-502",
    ]


def test_one_empty_page_of_several_is_not_a_failure():
    source = TalentioSource(Pages({SITE_URL: SITE, HOME_URL: "<html>No openings for this role</html>"}))
    assert [ref.source_id for ref in source.list_postings(target(HOME_URL, SITE_URL))] == ["acme-501"]


def test_pages_without_any_posting_are_a_failure_not_an_empty_list():
    """A list page that changed its shape would otherwise close every open posting of the company."""
    source = TalentioSource(Pages({SITE_URL: "<html>Renewed site</html>", SRE_URL: "<html></html>"}))
    with pytest.raises(SourceError):
        source.list_postings(target(SITE_URL))
    with pytest.raises(SourceError):
        source.fetch_posting(PostingRef(source_id="acme-501", url=SRE_URL))
