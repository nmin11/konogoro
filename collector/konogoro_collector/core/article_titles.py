"""Korean titles for the articles a report names.

Only articles likely to be named are translated: the top few of every week so far,
with some to spare, since a week's order still moves while its counts grow,
and the candidates of every month.
A translation belongs to the title it was made from;
when the page changes its title, the article is translated again.
"""

from collections.abc import Callable, Collection, Mapping
from datetime import date, timedelta
from typing import Any

from .monthly import article_candidates
from .report import TOP_ARTICLES, WEEK, top_articles
from .tidy import has_bare_kana

SPARE = 2

TITLES_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["titles"],
    "properties": {
        "titles": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["url", "title_ko"],
                "properties": {
                    "url": {"type": "string"},
                    "title_ko": {"type": "string", "minLength": 1},
                },
            },
        }
    },
}

TRANSLATOR_PROMPT = """\
You translate the titles of articles written by software developers in Japan into Korean,
for Korean developers who follow what the industry there is reading.

You are given JSON: {"titles": [{"url", "title"}]}. Answer with one title_ko for every url.

- Translate the meaning in natural Korean, as a Korean developer would write the title.
  Keep the tone of the original: casual stays casual, plain stays plain. Add nothing.
- Keep the names of products, technologies, companies and people as written
  (Claude Code, Kubernetes, まつもとゆきひろ becomes 마츠모토 유키히로).
- Leave no Japanese kana in the answer.
- A title often ends with the name of the blog or site after " - " or " | "; leave that part out.
- A title already in English is translated too, keeping its technical terms in English.
"""


def titles_wanted(
    articles: Collection[Mapping[str, Any]],
    today: date,
    excluded_sites: Collection[str],
    translated: Mapping[str, Mapping[str, str]],
) -> list[dict[str, str]]:
    """The articles a weekly or monthly report may name whose present title has no translation,
    each once."""
    if not articles:
        return []
    began = date.fromisoformat(min(article["posted_at"] for article in articles))
    named: dict[str, str] = {}
    start = began - timedelta(days=began.weekday())
    while start <= today:
        last = start + WEEK - timedelta(days=1)
        for article in top_articles(
            articles, start.isoformat(), last.isoformat(), excluded_sites, TOP_ARTICLES + SPARE
        ):
            named.setdefault(article["url"], article["title"])
        start += WEEK
    month = began.replace(day=1)
    while month <= today:
        for article in article_candidates(articles, month, excluded_sites):
            named.setdefault(article["url"], article["title"])
        month = (month.replace(day=28) + timedelta(days=4)).replace(day=1)
    return [
        {"url": url, "title": title}
        for url, title in named.items()
        if translated.get(url, {}).get("title") != title
    ]


def translate_titles(
    wanted: list[dict[str, str]],
    ask: Callable[[dict[str, Any]], dict[str, Any]],
    report: Callable[[str], None] = print,
) -> dict[str, dict[str, str]]:
    """The translations by address, each with the title it was made from.
    A title the answer skips, or leaves kana in, is reported and tried again next time."""
    if not wanted:
        return {}
    answer = ask({"titles": wanted})
    korean = {entry["url"]: entry["title_ko"].strip() for entry in answer["titles"]}
    done = {}
    for article in wanted:
        title_ko = korean.get(article["url"])
        if not title_ko:
            report(f"no translation: {article['url']}")
        elif has_bare_kana(title_ko):
            report(f"kana left: {article['url']}: {title_ko}")
        else:
            done[article["url"]] = {"title": article["title"], "title_ko": title_ko}
    return done
