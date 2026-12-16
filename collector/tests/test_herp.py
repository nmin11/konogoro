"""HERP lists a company's postings on one page and gives each as a JobPosting record.
Pages here are hand-written in the shape HERP serves; real postings are never committed."""

import json

import pytest

from konogoro_collector.core.models import PostingRef, Target
from konogoro_collector.core.ports import SourceError
from konogoro_collector.sources.herp import HerpSource

LIST_URL = "https://herp.careers/v1/acme"
SRE_URL = "https://herp.careers/v1/acme/aB3-dE_fGh1"
# HERP ids mix cases, so the id is taken from a hash of the address.
SRE_ID = "acme-4bcf50b6c5c8ef2e"


def card(posting_id: str, title: str) -> str:
    return f"""<div class="card__content"><div class="with-heading">
<a class="with-heading requisition-list-card__header-anchor" href="/v1/acme/{posting_id}">
<h2 class="requisition-list-card__header heading">{title}</h2></a>
<div class="requisition-list-card__text">仕事の概要</div>
<a class="career-page-group-name-tag-container" href="/v1/acme/requisition-groups/1111">
<span class="career-page-group-name-tag__text">Engineer</span></a></div></div>"""


LIST = f"""<html><body><div class="career-page-header">Acme 求人一覧</div>
{card("aB3-dE_fGh1", "【基盤】SRE /  インフラエンジニア")}
{card("zZ9yY8xX7wW6", "【営業】アカウントエグゼクティブ")}
{card("iN7ernSh1p00", "【長期インターン】ソフトウェアエンジニア")}
</body></html>"""

RECORD = {
    "@context": "https://schema.org/",
    "@type": "JobPosting",
    "title": "【基盤】SRE / インフラエンジニア",
    "description": "<h1>【基盤】SRE / インフラエンジニア</h1>\n\n<h2>仕事概要</h2>\n"
    "・決済基盤の運用<br>・監視の整備\n\n<h2>必須スキル</h2>\n・Kubernetesの運用経験<br>・日本語: ビジネスレベル"
    "\n\n<h2>応募概要</h2>\n\n<h3>給与</h3>\n年収 700万円〜1,100万円\n\n<h3>雇用形態</h3>\n正社員",
    # 2026-11-30 16:30 UTC is already December 1 in Japan.
    "datePosted": "2026-11-30T16:30:00.000Z",
    "hiringOrganization": {"@type": "Organization", "name": "株式会社アクメ"},
}
PAGE = f"""<html><head><script type="application/ld+json">{json.dumps(RECORD, ensure_ascii=False)}</script>
</head><body><div class="career-page-header">Acme</div>
<span class="career-page-group-name-tag__text">Engineer</span>
<span class="career-page-group-name-tag__text">基盤</span>
<div class="kv-table">企業名 株式会社アクメ</div></body></html>"""


class Pages:
    def __init__(self, pages: dict[str, str]):
        self.pages = pages

    def get(self, url: str) -> str:
        return self.pages[url]


def test_keeps_the_whole_posting_of_engineering_titles():
    source = HerpSource(Pages({LIST_URL: LIST, SRE_URL: PAGE}))
    target = Target("Acme", "herp", {"slug": "acme", "title_filter": "engineering"})

    refs = source.list_postings(target)

    assert [(ref.source_id, ref.url) for ref in refs] == [(SRE_ID, SRE_URL)]
    posting = source.fetch_posting(refs[0])
    assert posting.title == "【基盤】SRE / インフラエンジニア"
    assert posting.posted_at == "2026-12-01"
    assert posting.text == (
        "# 【基盤】SRE / インフラエンジニア\n\n"
        "## 会社名\n\n株式会社アクメ\n\n"
        "## 募集区分\n\nEngineer / 基盤\n\n"
        "## 仕事概要\n\n・決済基盤の運用\n・監視の整備\n\n"
        "## 必須スキル\n\n・Kubernetesの運用経験\n・日本語: ビジネスレベル\n\n"
        "## 応募概要\n\n### 給与\n\n年収 700万円〜1,100万円\n\n### 雇用形態\n\n正社員\n"
    )


def test_a_page_that_is_not_a_career_page_is_a_failure_not_an_empty_list():
    """An error page read as "no postings" would close every open posting of the company."""
    source = HerpSource(Pages({LIST_URL: "<html>Service unavailable</html>", SRE_URL: "<html></html>"}))
    with pytest.raises(SourceError):
        source.list_postings(Target("Acme", "herp", {"slug": "acme"}))
    with pytest.raises(SourceError):
        source.fetch_posting(PostingRef(source_id=SRE_ID, url=SRE_URL))
