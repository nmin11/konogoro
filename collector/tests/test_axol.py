"""axol lists a company's postings under categories and gives each as labelled fields.
Pages here are hand-written in the shape axol serves; real postings are never committed."""

import pytest

from konogoro_collector.core.models import PostingRef, Target
from konogoro_collector.core.ports import SourceError
from konogoro_collector.sources.axol import AxolSource

LIST_URL = "https://job.axol.jp/hy/c/acme/job/list"
DETAIL = "https://job.axol.jp/hy/c/acme/job/detail/"


def area(category: str, *items: tuple[str, str]) -> str:
    links = "".join(f'<div class="offer__list__item"><a href="{DETAIL}{code}">{title}</a></div>' for code, title in items)
    return f"""<div class="offer__list__area"><div class="offer__list__category">{category}</div>
<div class="offer__list">{links}</div></div>"""


LIST = f"""<html><body>{area("インフラエンジニア", ("abc123", "IN100_ネットワーク運用"), ("rIEiZq-PqkF", "IN101_クラウド基盤"))}
{area("営業", ("zzz999", "SA100_法人営業"))}</body></html>"""

PAGE = """<html><body><ul><li>求人一覧</li></ul><div class="job__offer__box__wrap">
<div class="job__offer__title"><span class="job__offer__title__text">IN101_クラウド基盤</span></div>
<div class="job__offer__detail"><div class="job__offer__detail__item">
<div class="job__offer__detail__title">職務内容</div>
<div class="job__offer__detail__text">クラウド基盤の設計<br>
・運用の自動化</div></div>
<div class="job__offer__detail__item"><div class="job__offer__detail__title">必須の経験・スキル</div>
<div class="job__offer__detail__text">・Linuxの運用経験<br>・日本語: ビジネスレベル</div></div>
<div class="job__offer__detail__item"><div class="job__offer__detail__title">備考</div>
<div class="job__offer__detail__text"> </div></div></div></div></body></html>"""


class Pages:
    def __init__(self, pages: dict[str, str]):
        self.pages = pages

    def get(self, url: str) -> str:
        return self.pages[url]


def test_keeps_the_fields_of_postings_under_the_wanted_categories():
    source = AxolSource(Pages({LIST_URL: LIST, f"{DETAIL}rIEiZq-PqkF": PAGE}))
    target = Target("Acme", "axol", {"path": "hy/c/acme", "categories": ["インフラエンジニア"]})

    refs = source.list_postings(target)

    # An id that mixes cases gives way to a hash of the address.
    assert [ref.source_id for ref in refs] == ["acme-abc123", "acme-89f5e524b499b3aa"]
    assert refs[1].url == f"{DETAIL}rIEiZq-PqkF"
    posting = source.fetch_posting(refs[1])
    assert posting.posted_at is None
    assert posting.text == (
        "# IN101_クラウド基盤\n\n"
        "## 職務内容\n\nクラウド基盤の設計\n・運用の自動化\n\n"
        "## 必須の経験・スキル\n\n・Linuxの運用経験\n・日本語: ビジネスレベル\n"
    )


def test_a_page_of_another_shape_is_a_failure_not_an_empty_list():
    """An error page read as "no postings" would close every open posting of the company."""
    source = AxolSource(Pages({LIST_URL: "<html>Maintenance</html>", f"{DETAIL}abc123": "<html></html>"}))
    with pytest.raises(SourceError):
        source.list_postings(Target("Acme", "axol", {"path": "hy/c/acme"}))
    with pytest.raises(SourceError):
        source.fetch_posting(PostingRef(source_id="acme-abc123", url=f"{DETAIL}abc123"))
