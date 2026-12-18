import json
from datetime import datetime, timezone

import pytest

from datetime import date

from konogoro_collector.adapters.article_files import FileArticleStore
from konogoro_collector.adapters.article_titles import (
    add_article_titles,
    read_article_titles,
    with_korean_titles,
)
from konogoro_collector.core.article_titles import titles_wanted, translate_titles
from konogoro_collector.core.report import weekly_reports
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


def test_translates_the_titles_a_report_may_name_and_again_when_a_title_changes(tmp_path):
    def article(site, bookmarks, title, posted_at="2026-12-02"):
        return {"url": f"https://{site}/a", "site": site, "title": title, "posted_at": posted_at, "bookmarks": bookmarks}

    articles = [
        article("zenn.dev", 300, "還暦が見えてきたエンジニアの現実"),
        article("tech.example.jp", 200, "AIに聞く前に考えること - Example Tech Blog"),
        article("news.example", 900, "ニュース"),
        article("old.example", 50, "先週の記事", posted_at="2026-11-25"),
        *(article(f"low{n}.example", 10 - n, f"下位の記事{n}") for n in range(6)),
    ]
    asked = []

    def ask(request):
        asked.append([entry["url"] for entry in request["titles"]])
        return {
            "titles": [
                {"url": "https://zenn.dev/a", "title_ko": "환갑이 보이기 시작한 엔지니어의 현실"},
                {"url": "https://tech.example.jp/a", "title_ko": "AI에 묻기 전에 考えること"},
                {"url": "https://old.example/a", "title_ko": "지난주의 글"},
            ]
        }

    def run():
        wanted = titles_wanted(articles, date(2026, 12, 9), {"news.example"}, read_article_titles(tmp_path))
        reports = []
        add_article_titles(tmp_path, translate_titles(wanted, ask, report=reports.append))
        return reports

    reports = run()
    # The top of every week so far with two to spare, then each month's candidates;
    # each once, and never an excluded site.
    assert asked[0] == [
        "https://old.example/a",
        "https://zenn.dev/a",
        "https://tech.example.jp/a",
        *(f"https://low{n}.example/a" for n in range(6)),
    ]
    assert [line.split(":")[0] for line in reports] == ["kana left", *["no translation"] * 6]

    named = with_korean_titles(articles, read_article_titles(tmp_path))
    (report,) = weekly_reports(
        [{"job_id": "a", "company": "Acme", "company_category": "", "posted_at": "2026-11-30",
          "first_seen_at": "2026-11-30", "baseline": False, "closed_at": None}],
        today=date(2026, 12, 9), articles=named, excluded_sites={"news.example"},
    )
    assert [a.get("title_ko") for a in report["articles"]] == ["환갑이 보이기 시작한 엔지니어의 현실", None, None]

    # What was translated is not asked again; a changed title is.
    run()
    assert "https://zenn.dev/a" not in asked[1]
    articles[0] = article("zenn.dev", 300, "還暦が見えてきたエンジニアの現実（追記あり）")
    run()
    assert "https://zenn.dev/a" in asked[2]
