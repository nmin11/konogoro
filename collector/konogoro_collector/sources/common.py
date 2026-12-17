"""What every source shares: which titles count as engineering,
and how posting HTML becomes the plain text that is stored."""

import hashlib
import re
from datetime import datetime, timedelta, timezone

from bs4 import BeautifulSoup, Comment, NavigableString, Tag

from ..core.ports import SourceError

JAPAN = timezone(timedelta(hours=9))

# Title filters: a posting is kept when its title matches the first pattern and not the second.
# 開発 alone is too broad (事業開発 is a business role),
# and short acronyms must stand alone ("Director" contains "cto").
TITLE_FILTERS = {
    "engineering": (
        re.compile(
            r"エンジニア|プログラマ|アーキテクト|テックリード"
            r"|(?<![事営]業)(?<!商品)(?<!組織)(?<!人材)(?<!店舗)開発"
            r"|サーバ|インフラ|フロントエンド|バックエンド|セキュリティ|機械学習|データサイエンティスト"
            r"|情報システム|情シス|社内SE"
            r"|テクニカルリード|(?:プロダクト|プロジェクト|プログラム)マネー?ジャ"
            r"|(?<![A-Za-z])(?:SRE|CRE|DBRE|QA|CTO|VPoE|iOS|Android|PdM|PjM|PMO)(?![A-Za-z])"
            r"|(?i:engineer|developer|programmer|architect|data scientist|machine learning"
            r"|product manager|project manager)"
        ),
        # Events, new-graduate hiring and non-regular work.
        re.compile(
            r"説明会|選考会|インターン|オープンカンパニー|アルバイト|フリーランス|新卒|\d{2}卒"
        ),
    ),
}

_BLOCK_TAGS = {"p", "div", "section", "table", "tr", "blockquote", "pre"}
_HEADING_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6"}


def title_matches(title_filter: str, title: str) -> bool:
    wanted, unwanted = TITLE_FILTERS[title_filter]
    return bool(wanted.search(title)) and not unwanted.search(title)


def html_to_text(html: str) -> str:
    """Plain text of a posting body an API gives as HTML.
    A heading that held only an image leaves no line behind."""
    text = to_text(BeautifulSoup(html, "html.parser"))
    text = re.sub(r"^#+[ \t]*$", "", text, flags=re.MULTILINE)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def japan_date(posted: str) -> str:
    """The day in Japan: sources give the time in UTC or another zone,
    and a morning posting is still yesterday there."""
    try:
        at = datetime.fromisoformat(posted.replace("Z", "+00:00"))
    except ValueError:
        return posted[:10]
    if at.tzinfo is None:
        return posted[:10]
    return at.astimezone(JAPAN).date().isoformat()


def inline_text(tag: Tag) -> str:
    return re.sub(r"\s+", " ", tag.get_text(" ")).strip()


def to_text(root: Tag, keep_newlines: bool = False) -> str:
    """Flatten HTML to plain text, keeping headings, list items and line breaks.

    keep_newlines is for text that carries literal newlines, such as HRMOS table cells.
    """
    text = "".join(_render(child, keep_newlines) for child in root.children)
    lines = [re.sub(r"[ \t\u3000]+$", "", line.lstrip(" \t")) for line in text.split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def _render(node, keep_newlines: bool) -> str:
    if isinstance(node, NavigableString):
        if keep_newlines:
            return re.sub(r"[ \t]+", " ", str(node))
        return re.sub(r"\s+", " ", str(node))
    if not isinstance(node, Tag) or node.name in {"script", "style"}:
        return ""

    name = node.name
    if name == "br":
        return "\n"
    if name in {"ul", "ol"}:
        items = [_list_item(item, keep_newlines) for item in node.find_all("li", recursive=False)]
        return "\n\n" + "\n".join(item for item in items if item) + "\n\n"

    inner = "".join(_render(child, keep_newlines) for child in node.children)
    if name in _HEADING_TAGS:
        return f"\n\n{'#' * max(2, int(name[1]))} {inner.strip()}\n\n"
    if name in _BLOCK_TAGS:
        return f"\n\n{inner}\n\n"
    return inner


def _list_item(item: Tag, keep_newlines: bool) -> str:
    lines = [line for line in to_text(item, keep_newlines).split("\n") if line.strip()]
    if not lines:
        return ""
    return "\n".join([f"- {lines[0]}", *(f"  {line}" for line in lines[1:])])


_SAFE_ID = re.compile(r"[a-z0-9][a-z0-9_-]*")


def safe_source_id(prefix: str, own_id: str, url: str) -> str:
    """Stable id for a posting, safe to use as a file name.
    A source's own id is kept when it is lower-case;
    one that mixes cases, which a file system may not tell apart, gives way to a hash of the address."""
    if not _SAFE_ID.fullmatch(own_id):
        own_id = hashlib.sha256(url.encode()).hexdigest()[:16]
    return f"{prefix}-{own_id}"


def drop_comments(root: Tag) -> None:
    """Remove HTML comments, which to_text would otherwise keep as text."""
    for comment in root.find_all(string=lambda text: isinstance(text, Comment)):
        comment.extract()


def check_title_filter(name: str | None, where: str) -> None:
    if name is not None and name not in TITLE_FILTERS:
        raise SourceError(f"{where}: unknown title_filter {name!r}")


def title_filter_patterns(name: str | None) -> list[str]:
    """The patterns behind a filter name, for a target's scope."""
    return [pattern.pattern for pattern in TITLE_FILTERS.get(name, ())]


def sections(title: str, parts: list[tuple[str, str]], body: str) -> str:
    """The stored text: the title, short labelled facts the page shows beside the body,
    then the body itself."""
    facts = [f"## {label}\n\n{value}" for label, value in parts if value]
    return "\n\n".join(part for part in [f"# {title}", *facts, body] if part).strip() + "\n"
