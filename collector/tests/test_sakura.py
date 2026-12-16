"""Sakura Internet writes its postings on its own site.
Pages here are hand-written in the shape the site serves; real postings are never committed."""

import json

import pytest

from konogoro_collector.core.models import PostingRef, Target
from konogoro_collector.core.ports import SourceError
from konogoro_collector.sources.sakura import LIST_URL, SakuraSource

SRE_URL = f"{LIST_URL}1000/"


def item(number: int, title: str) -> str:
    return f"""<li class="midcareer-details__element__list-item">
<a href="{LIST_URL}{number}/"><p class="midcareer-details__element__list-item__title">
    {title}  </p><ul class="midcareer-details__element__tag-list"><li>フルリモート可</li></ul></a></li>"""


LIST = f"""<html><body><ul>{item(1000, "SRE（クラウド基盤）")}{item(1001, "法務")}
{item(1000, "SRE（クラウド基盤）")}</ul></body></html>"""

RECORD = {"@type": "JobPosting", "title": "SRE", "datePosted": "2026-09-18T16:23:19+0900"}
PAGE = f"""<html><head><script type="application/ld+json">{json.dumps(RECORD)}</script></head><body>
<div class="c-l-lower-mv">MID CAREER 経験者採用</div>
<section class="md-section _job"><div class="md-section__head">
<h1 class="c-headline"><span> インフラエンジニア </span><b>SRE（クラウド基盤）</b></h1>
<ul class="md-section__tag-list"><li>フルリモート可</li><li>#さくらのクラウド</li></ul></div>
<div class="md-section__desc"><h2>業務内容</h2><p>クラウド基盤の運用<br>監視の整備</p></div></section>
<section class="md-section _apply"><h2>応募要項</h2><dl><dt>必要な経験スキル</dt>
<dd><p>・Linuxの運用経験<br>・日本語: ビジネスレベル</p></dd><dt>給与</dt><dd><p>年収 700万円〜1,600万円</p></dd></dl></section>
<section class="md-section _flow"><h2>選考の流れ</h2><ul><li>書類選考</li><li>面接1〜2回</li></ul></section>
<div class="md-back">一覧に戻る</div></body></html>"""


class Pages:
    def __init__(self, pages: dict[str, str]):
        self.pages = pages

    def get(self, url: str) -> str:
        return self.pages[url]


def test_keeps_the_work_the_conditions_and_the_selection_steps_of_engineering_postings():
    source = SakuraSource(Pages({LIST_URL: LIST, SRE_URL: PAGE}))

    refs = source.list_postings(Target("Sakura Internet", "sakura", {"title_filter": "engineering"}))

    assert [(ref.source_id, ref.url) for ref in refs] == [("sakura-1000", SRE_URL)]
    posting = source.fetch_posting(refs[0])
    assert posting.title == "インフラエンジニア SRE（クラウド基盤）"
    assert posting.posted_at == "2026-09-18"
    assert posting.text == (
        "# インフラエンジニア SRE（クラウド基盤）\n\n"
        "## 特徴\n\n- フルリモート可\n- #さくらのクラウド\n\n"
        "## 業務内容\n\nクラウド基盤の運用\n監視の整備\n\n"
        "## 応募要項\n\n必要な経験スキル\n\n・Linuxの運用経験\n・日本語: ビジネスレベル\n\n"
        "給与\n\n年収 700万円〜1,600万円\n\n"
        "## 選考の流れ\n\n- 書類選考\n- 面接1〜2回\n"
    )


def test_a_page_of_another_shape_is_a_failure_not_an_empty_list():
    """A renewed site read as "no postings" would close every open posting."""
    source = SakuraSource(Pages({LIST_URL: "<html>Renewed</html>", SRE_URL: "<html></html>"}))
    with pytest.raises(SourceError):
        source.list_postings(Target("Sakura Internet", "sakura", {}))
    with pytest.raises(SourceError):
        source.fetch_posting(PostingRef(source_id="sakura-1000", url=SRE_URL))
