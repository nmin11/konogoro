"""Collect the articles developers in Japan are reading."""

from collections.abc import Callable, Iterable

from .ports import ArticleList, ArticleStore, SourceError


def collect_articles(
    lists: Iterable[ArticleList],
    store: ArticleStore,
    report: Callable[[str], None] = print,
) -> int:
    """Returns the number of failures.

    Only the lists are read, never the articles themselves:
    what is kept is the address, the title and how many people bookmarked it.
    An article stays on a list for days while its count grows,
    so each day's reading brings the count up to date.
    """
    failures = 0
    try:
        for source in lists:
            try:
                articles = source.list_articles()
            except SourceError as error:
                report(f"{source.name}: list failed: {error}")
                failures += 1
                continue
            new = store.record(articles)
            report(f"{source.name}: listed {len({article.url for article in articles})}; new {new}")
    finally:
        store.flush()
    return failures
