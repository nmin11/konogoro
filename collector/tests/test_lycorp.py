"""LINE Yahoo writes its postings on its own site.
Pages here are hand-written in the shape the site serves; real postings are never committed."""

import pytest

from konogoro_collector.core.models import PostingRef, Target
from konogoro_collector.core.ports import SourceError
from konogoro_collector.sources.lycorp import LIST_URL, LycorpSource

SRE_URL = f"{LIST_URL}ly00828/"


def item(code: str, category: str, title: str) -> str:
    return f"""<li><a href="{LIST_URL}{code}/"><div class="category">{category}</div>
<div class="title"><span>{title}</span></div><p>概要</p></a>
<ul class="tag"><li><button type="button">SRE</button></li><li><button type="button">事業横断</button></li></ul></li>"""


LIST = f"""<html><body><ul>{item("ly00828", "エンジニアリング", "SRE / Cloud Platform")}
{item("ly00900", "コーポレート", "財務経理")}</ul></body></html>"""

PAGE = """<html><body><div class="page-heading-lv3"><div class="inner"><h1>SRE / Cloud Platform</h1></div></div>
<div class="article-inner"><div class="center"><a class="c-button" href="/apply">応募する</a></div>
<nav><ul><li><a href="#anc01">概要</a></li></ul></nav>
<h2 id="anc01">ポジション概要</h2><p class="c-body">クラウド基盤の信頼性を担当します。</p>
<table><tbody><tr><th scope="row">勤務地</th><td>赤坂オフィス</td></tr>
<tr><th scope="row">想定年収</th><td>800万円～1,300万円</td></tr></tbody></table>
<h2>応募要件</h2><h3>必須の経験・スキル</h3><ul class="c-list"><li>Kubernetesの運用経験</li><li>日本語: ビジネスレベル</li></ul>
<div><a class="c-button" href="/apply">応募する</a></div>
<h2>関連ポジション</h2><div class="ly-jd-related-lead">同一職種の求人を見る</div>
<ul class="ly-related-job-list"><li>別の求人 年収1,500万円</li></ul><p class="ly-jd-related-all">すべての求人を見る</p>
<!-- /.article-inner --></div></body></html>"""


class Pages:
    def __init__(self, pages: dict[str, str]):
        self.pages = pages

    def get(self, url: str) -> str:
        return self.pages[url]


def test_keeps_the_posting_without_the_other_postings_shown_below_it():
    source = LycorpSource(Pages({LIST_URL: LIST, SRE_URL: PAGE}))

    refs = source.list_postings(Target("LINE Yahoo", "lycorp", {"categories": ["エンジニアリング"]}))

    assert [(ref.source_id, ref.url) for ref in refs] == [("lycorp-ly00828", SRE_URL)]
    posting = source.fetch_posting(refs[0])
    assert posting.posted_at is None
    assert posting.text == (
        "# SRE / Cloud Platform\n\n"
        "## カテゴリ\n\nエンジニアリング\n\n"
        "## 職種・領域\n\n- SRE\n- 事業横断\n\n"
        "## ポジション概要\n\nクラウド基盤の信頼性を担当します。\n\n"
        "勤務地：赤坂オフィス\n\n想定年収：800万円～1,300万円\n\n"
        "## 応募要件\n\n### 必須の経験・スキル\n\n- Kubernetesの運用経験\n- 日本語: ビジネスレベル\n"
    )


def test_a_page_of_another_shape_is_a_failure_not_an_empty_list():
    """A renewed site read as "no postings" would close every open posting."""
    source = LycorpSource(Pages({LIST_URL: "<html>Renewed</html>", SRE_URL: "<html></html>"}))
    with pytest.raises(SourceError):
        source.list_postings(Target("LINE Yahoo", "lycorp", {}))
    with pytest.raises(SourceError):
        source.fetch_posting(PostingRef(source_id="lycorp-ly00828", url=SRE_URL))
