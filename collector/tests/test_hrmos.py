"""Tests use hand-written HTML shaped like HRMOS pages. Real postings are
never committed to this repository."""

import pytest

from konogoro_collector.core.models import PostingRef, Target
from konogoro_collector.core.ports import SourceError
from konogoro_collector.sources import hrmos

LIST_HTML = """
<section id="jsi-joblist"><h2 class="pg-count"> 全 3 件中 2 件 を表示しています </h2><ul>
  <li class="pg-list-cassette jsc-joblist-cassette">
    <a href="https://hrmos.co/pages/acme/jobs/001"><h2>Backend</h2></a></li>
  <li class="pg-list-cassette jsc-joblist-cassette">
    <a href="/pages/acme/jobs/002"><h2>Frontend</h2></a></li>
  <li class="pg-list-cassette jsc-joblist-cassette">
    <a href="https://hrmos.co/pages/other/jobs/999"><h2>Other company</h2></a></li>
</ul></section>
<nav class="pg-pagenation"><ol><li class="current">1</li>
  <li><a href="https://hrmos.co/pages/acme/jobs?category=7&page=2">2</a></li></ol></nav>
"""

LIST_PAGE_2_HTML = """
<section id="jsi-joblist"><h2 class="pg-count"> 全 3 件中 1 件 を表示しています </h2><ul>
  <li class="pg-list-cassette jsc-joblist-cassette">
    <a href="https://hrmos.co/pages/acme/jobs/003"><h2>SRE</h2></a></li>
</ul></section>
<nav class="pg-pagenation"><ol>
  <li><a href="https://hrmos.co/pages/acme/jobs?category=7">1</a></li>
  <li class="current">2</li></ol></nav>
"""

POSTING_HTML = """
<script type="application/ld+json">
  {"@type": "JobPosting", "datePosted": "2026-03-24T02:57:35.000Z"}
</script>
<h1 class="sg-corporate-name"> Backend
  Engineer </h1>
<article class="pg-body">
  <section class="pg-markdown jsc-markdown-text">
    <h2>私たちについて</h2>
    <p>Acmeは道具を作る会社です。</p>
  </section>
  <section class="pg-markdown jsc-markdown-text">
    <h2>業務内容</h2>
    <p>APIの開発<br/>運用</p>
    <ul>
      <li>Go</li>
      <li><p>Kubernetes</p></li>
    </ul>
  </section>
  <section class="pg-descriptions"><table>
    <tr><th>給与</th><td>年収 600万円
賞与あり</td></tr>
  </table></section>
  <section class="pg-descriptions"><table>
    <tr><th>会社名</th><td>Acme</td></tr>
  </table></section>
  <section class="pg-apply-box"><a>応募する</a></section>
</article>
"""


class FakeFetcher:
    def __init__(self, pages: dict[str, str]):
        self.pages = pages
        self.requested: list[str] = []

    def get(self, url: str) -> str:
        self.requested.append(url)
        return self.pages[url]


def test_list_url_adds_category():
    assert hrmos.list_url("acme") == "https://hrmos.co/pages/acme/jobs"
    assert hrmos.list_url("acme", "7") == "https://hrmos.co/pages/acme/jobs?category=7"


def test_parse_list_keeps_only_this_company_and_finds_pages():
    page = hrmos.parse_list(LIST_HTML, hrmos.list_url("acme", "7"), "acme")
    assert page.job_urls == [
        "https://hrmos.co/pages/acme/jobs/001",
        "https://hrmos.co/pages/acme/jobs/002",
    ]
    assert page.next_urls == ["https://hrmos.co/pages/acme/jobs?category=7&page=2"]
    assert page.total == 3


def test_parse_posting_text():
    posting = hrmos.parse_posting(POSTING_HTML)
    assert posting.title == "Backend Engineer"
    assert posting.posted_at == "2026-03-24"
    assert posting.text == (
        "# Backend Engineer\n\n"
        "## 私たちについて\n\n"
        "Acmeは道具を作る会社です。\n\n"
        "## 業務内容\n\n"
        "APIの開発\n運用\n\n"
        "- Go\n- Kubernetes\n\n"
        "## 給与\n\n"
        "年収 600万円\n賞与あり\n"
    )
    assert posting.coverage >= 1


@pytest.mark.parametrize(
    ("posted", "day"),
    [
        ("2026-12-08T06:39:48.000Z", "2026-12-08"),
        ("2026-12-08T23:00:00.000Z", "2026-12-09"),  # 08:00 in Japan, the next day
        ("2026-12-08", "2026-12-08"),
    ],
)
def test_posted_at_is_the_day_in_japan(posted, day):
    html = POSTING_HTML.replace("2026-03-24T02:57:35.000Z", posted)
    assert hrmos.parse_posting(html).posted_at == day


def test_coverage_drops_when_the_page_has_text_the_parser_does_not_keep():
    """A layout change that moves the role into a section the parser does not
    know must show up as low coverage, not pass silently."""
    html = POSTING_HTML.replace(
        '<section class="pg-descriptions">',
        f'<section class="pg-new-layout"><p>{"必須スキル" * 20}</p></section><section class="pg-descriptions">',
        1,
    )
    assert hrmos.parse_posting(html).coverage < 0.5


def test_parse_posting_rejects_other_pages():
    with pytest.raises(SourceError):
        hrmos.parse_posting("<html><body>not found</body></html>")


def test_source_id_is_stable_and_file_safe():
    url = "https://hrmos.co/pages/acme/jobs/0004175"
    assert hrmos.source_id("acme", url) == "acme-0004175"
    odd = hrmos.source_id("acme", "https://hrmos.co/pages/acme/jobs/Ab%20C")
    assert odd == hrmos.source_id("acme", "https://hrmos.co/pages/acme/jobs/Ab%20C")
    assert odd.startswith("acme-") and odd.isascii() and "%" not in odd


def test_source_lists_every_page_of_each_category_once():
    fetcher = FakeFetcher(
        {
            "https://hrmos.co/pages/acme/jobs?category=7": LIST_HTML,
            "https://hrmos.co/pages/acme/jobs?category=7&page=2": LIST_PAGE_2_HTML,
        }
    )
    target = Target("Acme", "hrmos", {"slug": "acme", "categories": ["7"]})

    refs = hrmos.HrmosSource(fetcher).list_postings(target)

    assert refs == [
        PostingRef("acme-001", "https://hrmos.co/pages/acme/jobs/001"),
        PostingRef("acme-002", "https://hrmos.co/pages/acme/jobs/002"),
        PostingRef("acme-003", "https://hrmos.co/pages/acme/jobs/003"),
    ]
    assert len(fetcher.requested) == 2


def test_a_list_read_short_is_a_failure_not_a_shorter_list():
    """When the links to the later pages stop being found, the postings on them must not look closed."""
    first_page_only = LIST_HTML.split("<nav")[0]
    fetcher = FakeFetcher({"https://hrmos.co/pages/acme/jobs?category=7": first_page_only})
    target = Target("Acme", "hrmos", {"slug": "acme", "categories": ["7"]})

    with pytest.raises(SourceError, match="page says 3 postings, found 2"):
        hrmos.HrmosSource(fetcher).list_postings(target)


def test_source_fetches_a_posting():
    ref = PostingRef("acme-001", "https://hrmos.co/pages/acme/jobs/001")
    posting = hrmos.HrmosSource(FakeFetcher({ref.url: POSTING_HTML})).fetch_posting(ref)
    assert posting.title == "Backend Engineer"


@pytest.mark.parametrize(
    "title",
    ["Webバックエンドエンジニア", "【ブルーアーカイブ】Webフロントエンド開発", "QAリード", "Senior iOS Engineer", "社内SE", "Lead CRE", "DBRE", "AIプロダクト開発PdM", "プロダクトマネージャー", "PMO Specialist", "Senior Product Manager"],
)
def test_engineering_filter_keeps_engineering_titles(title):
    assert hrmos.title_matches("engineering", title)


@pytest.mark.parametrize(
    "title",
    ["事業開発マネージャー", "Localization Director", "翻訳／LQAスタッフ", "新卒エンジニア向け会社説明会", "[28卒]インフラエンジニア", "経理", "PMM(プロダクトマーケティングマネージャー)"],
)
def test_engineering_filter_drops_other_titles(title):
    assert not hrmos.title_matches("engineering", title)


def test_title_filter_limits_the_postings_listed():
    fetcher = FakeFetcher({hrmos.list_url("acme"): LIST_HTML.replace("Frontend", "Sales")})
    target = Target(company="Acme", source="hrmos", options={"slug": "acme", "title_filter": "engineering"})
    # "Backend" alone is not a role name the filter knows; give it one.
    fetcher.pages[hrmos.list_url("acme")] = fetcher.pages[hrmos.list_url("acme")].replace(
        "Backend", "Backend Engineer"
    )
    fetcher.pages["https://hrmos.co/pages/acme/jobs?category=7&page=2"] = LIST_PAGE_2_HTML
    fetcher.pages[hrmos.list_url("acme", "7")] = fetcher.pages[hrmos.list_url("acme")]

    refs = hrmos.HrmosSource(fetcher).list_postings(target)

    assert [ref.url for ref in refs] == [
        "https://hrmos.co/pages/acme/jobs/001",
        "https://hrmos.co/pages/acme/jobs/003",
    ]
    assert refs.passed_over == 1  # the sales posting: the list was read, not empty


def test_unknown_title_filter_is_an_error():
    target = Target(company="Acme", source="hrmos", options={"slug": "acme", "title_filter": "nope"})

    with pytest.raises(SourceError, match="unknown title_filter"):
        hrmos.HrmosSource(FakeFetcher({})).list_postings(target)


def test_scope_changes_with_categories_and_filters():
    source = hrmos.HrmosSource(fetcher=None)
    base = source.scope(Target("Acme", "hrmos", {"slug": "acme", "categories": ["1", "2"]}))
    assert base == source.scope(Target("Acme", "hrmos", {"slug": "acme", "categories": ["2", "1"]}))
    assert base != source.scope(Target("Acme", "hrmos", {"slug": "acme", "categories": ["1"]}))
    assert base != source.scope(
        Target("Acme", "hrmos", {"slug": "acme", "categories": ["1", "2"], "title_filter": "engineering"})
    )
