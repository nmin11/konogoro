"""Recruit writes its postings on its own site, listed by kind of work.
Pages here are hand-written in the shape the site serves; real postings are never committed."""

import pytest

from konogoro_collector.core.models import PostingRef, Target
from konogoro_collector.core.ports import SourceError
from konogoro_collector.sources.recruit import BASE_URL, RecruitSource

LIST_URL = f"{BASE_URL}job-200/"
ML_URL = f"{BASE_URL}jobid-a02Q9000AbCdEfIAY/"


def item(code: str, title: str) -> str:
    return f"""<li><a href="/employment/mid-career/position/jobid-{code}/">
<p class="position-list_title">{title}</p><dl class="position-list_data"><dt>勤務地</dt><dd>首都圏</dd></dl></a></li>"""


FIRST = f"""<html><body><p>3件を絞り込む</p><ul>{item("a02Q9000AbCdEfIAY", "シニア機械学習エンジニア")}
{item("a02Q9000ZzYyXxIAE", "シニアデータエンジニア")}</ul><a href="{LIST_URL}?page=2">次へ</a></body></html>"""
SECOND = f"""<html><body><p>3件を絞り込む</p><ul>{item("a022w0000QqWwEeAA4", "シニアソフトウェアエンジニア")}</ul></body></html>"""

PAGE = """<html><body><main><ul><li>キャリア採用トップ</li></ul><!-- /.breadcrumbs -->
<h1 class="page-title">Requirements 募集要項 シニア機械学習エンジニア</h1><div>応募する</div>
<section class="data-text section"><h2>募集内容</h2><section class="content"><h3>仕事の内容</h3>
<p>レコメンドの開発<br>モデルの運用</p></section><!-- /.content -->
<section class="content"><h3>応募要件（MUST）</h3><p>・機械学習の実務経験<br>・日本語: ビジネスレベル</p></section></section>
<section class="data-text section"><h2>待遇</h2><section class="content"><h3>報酬（給与賞与）</h3><p>年収 800万円〜1,500万円</p></section></section>
<section class="registration-guide"><h2>キャリア登録</h2><p>登録する</p></section></main></body></html>"""


class Pages:
    def __init__(self, pages: dict[str, str]):
        self.pages = pages

    def get(self, url: str) -> str:
        return self.pages[url]


def test_reads_every_page_of_the_list_and_keeps_the_posting_without_the_site_around_it():
    source = RecruitSource(Pages({LIST_URL: FIRST, f"{LIST_URL}?page=2": SECOND, ML_URL: PAGE}))

    refs = source.list_postings(Target("Recruit", "recruit", {"job_groups": [200]}))

    assert [ref.source_id for ref in refs] == [
        "recruit-a02q9000abcdefiay",
        "recruit-a02q9000zzyyxxiae",
        "recruit-a022w0000qqwweeaa4",
    ]
    assert refs[0].url == ML_URL
    posting = source.fetch_posting(refs[0])
    assert posting.title == "シニア機械学習エンジニア"
    assert posting.text == (
        "# シニア機械学習エンジニア\n\n"
        "## 募集内容\n\n### 仕事の内容\n\nレコメンドの開発\nモデルの運用\n\n"
        "### 応募要件（MUST）\n\n・機械学習の実務経験\n・日本語: ビジネスレベル\n\n"
        "## 待遇\n\n### 報酬（給与賞与）\n\n年収 800万円〜1,500万円\n"
    )


def test_a_page_of_another_shape_is_a_failure_not_an_empty_list():
    """A renewed site read as "no postings" would close every open posting."""
    source = RecruitSource(Pages({LIST_URL: "<html>Renewed</html>", ML_URL: "<html></html>"}))
    with pytest.raises(SourceError):
        source.list_postings(Target("Recruit", "recruit", {"job_groups": [200]}))
    with pytest.raises(SourceError):
        source.fetch_posting(PostingRef(source_id="recruit-x", url=ML_URL))
