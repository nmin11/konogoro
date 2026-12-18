import json
from datetime import datetime, timezone

import pytest

from konogoro_collector.adapters.article_files import FileArticleStore
from konogoro_collector.core.articles import collect_articles
from konogoro_collector.core.ports import SourceError
from konogoro_collector.sources.hatena import CATEGORIES, HatenaSource, parse_list


def entry(url, title, users, day, top_category="テクノロジー", image=True):
    """One entry as the popular list marks it up."""
    kind = " entrylist-image-entry" if image else ""
    return f"""
<li class="cat-it{kind} js-keyboard-selectable-item">
  <div class="entrylist-contents">
    <div class="js-bookmark-stock-button is-hidden">
      <button class="readlater-button" title="あとで読む" data-href="{url}"><span>あとで読む</span></button>
    </div>
    <div class="entrylist-contents-main">
      <h3 class="entrylist-contents-title">
        <a href="{url}"
           title="{title}"
           target="_blank" rel="noopener"
           class="js-keyboard-openable"
           data-entry-id="4797392379818093634"
           data-entry-category="{top_category}">{title}</a>
      </h3>
      <span class="entrylist-contents-users">
        <a href="/entry/s/{url.removeprefix('https://')}" title="すべてのブックマークを見る"><span>{users}</span> users</a>
      </span>
      <p class="entrylist-contents-domain">
        <a href="/site/example.com/"><img src="https://cdn.example/favicon" class="favicon" alt="" /><span>example.com</span></a>
      </p>
      <div class="entrylist-contents-body">
        <a href="/entry/s/{url.removeprefix('https://')}" title="すべてのブックマークを見る">
          <p class="entrylist-contents-description">記事の冒頭がここに入る。</p>
        </a>
      </div>
      <div class="entrylist-contents-detail">
        <ul class="entrylist-contents-meta">
          <li class="entrylist-contents-category"><a href="/hotentry/it">テクノロジー</a></li>
          <li class="entrylist-contents-date">{day}</li>
        </ul>
        <ul class="entrylist-contents-tags"><li><a href="/q/AI">AI</a></li></ul>
      </div>
    </div>
  </div>
</li>"""


def page(entries, lead=""):
    """A popular list: a lead entry, the list, then new Hatena Blog posts every list ends with."""
    return f"""<html><head><title>はてなブックマーク - 人気エントリー - テクノロジー - プログラミング</title></head><body>
<div class="entrylist-header"><ul class="entrylist-header-main">{lead}</ul></div>
<section class="entrylist-unit"><div class="entrylist-main"><div class="entrylist-wrapper">
<ul class="entrylist-item js-hotentries is-nativeads-loading">{entries}</ul>
</div></div></section>
<section class="entrylist-unit js-recententry-hatenablog">
<ul class="entrylist-item issue-unit is-nativeads-loading">
{entry("https://someone.hatenablog.com/entry/new", "ブログの新着", 8, "2026/12/18 12:46")}
</ul></section>
</body></html>"""


TERMINAL = entry("https://tellme.example/post/terminal/", "ターミナルを乗り換えた話", 190, "2026/12/17 21:44")
LEAN = entry("https://blog.example/lean &amp; proofs", "今すぐ証明を書こう - blog", 302, "2026/11/30 23:50", image=False)
GAME = entry("https://news.example/retro", "30年前のゲームを復刻", 72, "2026/12/17 11:11", top_category="アニメとゲーム")


class Pages:
    def __init__(self, pages):
        self.pages = list(pages)
        self.asked = []

    def get(self, url):
        self.asked.append(url)
        return self.pages.pop(0)


def test_keeps_the_development_entries_of_a_list_with_their_counts():
    articles = parse_list(page(LEAN + GAME, lead=TERMINAL), "プログラミング")

    assert [(a.url, a.title, a.posted_at, a.bookmarks) for a in articles] == [
        ("https://tellme.example/post/terminal/", "ターミナルを乗り換えた話", "2026-12-17", 190),
        ("https://blog.example/lean & proofs", "今すぐ証明を書こう - blog", "2026-11-30", 302),
    ]
    # A list that lost its entries, or an entry that lost its count, means the page changed.
    with pytest.raises(SourceError):
        parse_list(page(GAME), "プログラミング")
    with pytest.raises(SourceError):
        parse_list(page(TERMINAL.replace("<span>190</span> users", "")), "プログラミング")


def test_counts_grow_over_days_and_an_article_stays_in_the_month_it_appeared(tmp_path):
    days = iter([datetime(2026, 12, 17, 22, tzinfo=timezone.utc), datetime(2026, 12, 18, 22, tzinfo=timezone.utc)])
    reports = []

    def run(programming, engineer):
        store = FileArticleStore(tmp_path, clock=lambda day=next(days): day)
        fetcher = Pages([programming, engineer])
        failures = collect_articles([HatenaSource(fetcher)], store, report=reports.append)
        assert len(fetcher.asked) == len(CATEGORIES)
        return failures

    assert run(page(TERMINAL + LEAN), page(TERMINAL)) == 0
    grown = TERMINAL.replace("<span>190</span>", "<span>412</span>")
    assert run(page(grown), page(LEAN.replace("今すぐ", "いますぐ"))) == 0

    december = json.loads((tmp_path / "articles" / "2026-12.json").read_text(encoding="utf-8"))
    november = json.loads((tmp_path / "articles" / "2026-11.json").read_text(encoding="utf-8"))
    assert december == {
        "https://tellme.example/post/terminal/": {
            "title": "ターミナルを乗り換えた話",
            "posted_at": "2026-12-17",
            "first_seen_at": "2026-12-18",
            "last_seen_at": "2026-12-19",
            "bookmarks": 412,
            "categories": ["エンジニア", "プログラミング"],
        }
    }
    assert november["https://blog.example/lean & proofs"]["title"] == "いますぐ証明を書こう - blog"
    assert november["https://blog.example/lean & proofs"]["categories"] == ["エンジニア", "プログラミング"]
    assert reports == ["hatena: listed 2; new 2", "hatena: listed 2; new 0"]
    assert [(a["site"], a["bookmarks"]) for a in FileArticleStore(tmp_path).read_all()] == [
        ("blog.example", 302),
        ("tellme.example", 412),
    ]


def test_a_list_that_cannot_be_read_is_a_failure_and_loses_nothing(tmp_path):
    store = FileArticleStore(tmp_path, clock=lambda: datetime(2026, 12, 17, 22, tzinfo=timezone.utc))
    assert collect_articles([HatenaSource(Pages([page(TERMINAL), page(TERMINAL)]))], store, report=lambda _: None) == 0
    before = (tmp_path / "articles" / "2026-12.json").read_text(encoding="utf-8")

    store = FileArticleStore(tmp_path, clock=lambda: datetime(2026, 12, 18, 22, tzinfo=timezone.utc))
    broken = HatenaSource(Pages([page(TERMINAL), "<html><body>メンテナンス中</body></html>"]))
    assert collect_articles([broken], store, report=lambda _: None) == 1
    assert (tmp_path / "articles" / "2026-12.json").read_text(encoding="utf-8") == before
