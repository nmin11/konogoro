"""One HTML page for checking extractions against the raw text by eye.

It holds raw posting text, so it is written to the private data repository only.
"""

from html import escape
from typing import Any

from ..core.extract import QUOTE_FIELDS
from ..core.models import RawPosting

# Each quote field is highlighted in the raw text with its own colour.
QUOTES = dict(zip(QUOTE_FIELDS, ("ja", "en", "overseas", "visa", "screen", "aptitude")))

GROUPS = [
    ("직군과 직급", ["role", "level"]),
    ("스택", ["stack_required", "stack_preferred", "stack_any_of", "new_requirements"]),
    ("경력", ["experience_years_min"]),
    ("일본어", ["japanese_level", "jlpt_min", "japanese_preferred", "jlpt_preferred", "japanese_source_text"]),
    ("영어", ["english_level", "toeic_min", "english_preferred", "toeic_preferred", "english_source_text", "language_either"]),
    ("지원 조건", ["overseas_application", "overseas_source_text", "visa_support", "visa_source_text"]),
    ("기술 전형", ["coding_test", "tech_assignment", "tech_screening_source_text", "aptitude_test", "aptitude_source_text"]),
    ("급여", ["salary_min", "salary_max", "salary_monthly_min", "salary_monthly_max", "pay_example_source_text"]),
    ("고정 잔업비", ["fixed_overtime", "fixed_overtime_hours", "fixed_overtime_pay_min", "fixed_overtime_pay_max", "fixed_overtime_source_text"]),
    ("상여와 퇴직금", ["bonus", "bonus_times", "bonus_months", "bonus_source_text", "retirement_pay", "retirement_source_text"]),
    ("근무", ["hiring_entity", "location", "remote", "employment_type", "engagement", "engagement_source_text", "benefits", "new_benefits"]),
    ("날짜", ["posted_at", "closes_at"]),
]

STYLE = """
:root { --bg:#fff; --fg:#1c1c1c; --muted:#6b6b6b; --line:#dedede; --panel:#f6f6f4;
  --ja:#ffe08a; --en:#b9e0ff; --overseas:#ffc9b0; --visa:#c9f0c0; --screen:#f3c6f0; --aptitude:#c8cdf5; }
@media (prefers-color-scheme: dark) { :root { --bg:#161616; --fg:#e6e6e6; --muted:#9a9a9a;
  --line:#333; --panel:#1f1f1f; --ja:#6b5200; --en:#0f4a73; --overseas:#7a3415; --visa:#24551c; --screen:#5c2759; --aptitude:#2f3675; } }
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--fg);
  font:14px/1.6 -apple-system,"Apple SD Gothic Neo","Hiragino Sans",sans-serif; }
header, nav, article { padding:16px 24px; }
h1 { font-size:20px; margin:0 0 4px; } h2 { font-size:17px; margin:0; } h3 { font-size:13px; margin:16px 0 4px; color:var(--muted); }
a { color:inherit; } .muted { color:var(--muted); }
nav ol { margin:8px 0 0; padding-left:24px; columns:2; }
article { border-top:2px solid var(--line); }
.cols { display:grid; grid-template-columns:1fr 1fr; gap:24px; margin-top:12px; }
@media (max-width:900px) { .cols { grid-template-columns:1fr; } nav ol { columns:1; } }
.raw { white-space:pre-wrap; overflow-wrap:anywhere; background:var(--panel); padding:12px;
  border-radius:6px; max-height:85vh; overflow:auto; margin:0; font:inherit; }
.side { max-height:85vh; overflow:auto; }
table { border-collapse:collapse; width:100%; }
th, td { text-align:left; vertical-align:top; padding:3px 8px 3px 0; border-bottom:1px solid var(--line); }
th { font-weight:normal; color:var(--muted); width:11.5em; font-family:ui-monospace,monospace; font-size:12px; }
td { overflow-wrap:anywhere; white-space:pre-wrap; }
mark { color:inherit; border-radius:2px; padding:1px 0; }
.ja { background:var(--ja); } .overseas { background:var(--overseas); } .en { background:var(--en); } .visa { background:var(--visa); } .screen { background:var(--screen); } .aptitude { background:var(--aptitude); }
.warn { color:#c0392b; font-weight:600; }
.unknown { color:var(--muted); }
ul { margin:0; padding-left:18px; }
"""


def render_review(pairs: list[tuple[RawPosting, dict[str, Any]]]) -> str:
    """pairs: each raw posting with the job record extracted from it."""
    index = "".join(
        f'<li><a href="#{escape(job["job_id"])}">{escape(job["company"])} · '
        f"{escape(_title(job))}</a></li>"
        for _, job in pairs
    )
    legend = " ".join(f'<mark class="{css}">{name}</mark>' for name, css in QUOTES.items())
    body = "".join(_posting(number, raw, job) for number, (raw, job) in enumerate(pairs, 1))
    return (
        '<!doctype html><html lang="ko"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>konogoro 검수</title><style>{STYLE}</style></head><body>"
        f"<header><h1>검수: 원문과 추출 결과</h1>"
        f'<div class="muted">공고 {len(pairs)}건 · 원문에서 인용한 문장: {legend}</div></header>'
        f"<nav><ol>{index}</ol></nav>{body}</body></html>\n"
    )


def _posting(number: int, raw: RawPosting, job: dict[str, Any]) -> str:
    extracted, translation = job["extracted"], job["translation"]
    groups = "".join(
        f"<h3>{title}</h3><table>"
        + "".join(_row(field, extracted[field], raw.text) for field in fields if field in extracted)
        + "</table>"
        for title, fields in GROUPS
    )
    korean = _translation(translation) if translation else ""
    return (
        f'<article id="{escape(job["job_id"])}">'
        f"<h2>{number}. {escape(_title(job))}</h2>"
        f"<div>{escape(extracted['title_ja'])}</div>"
        f'<div class="muted">{escape(job["company"])} · <a href="{escape(raw.url)}">원문 페이지</a>'
        f" · {escape(job['job_id'])} · {escape(job['extraction_model'])}</div>"
        f'<div class="cols"><pre class="raw">{_highlight(raw.text, extracted)}</pre>'
        f'<div class="side">{groups}{korean}</div></div></article>'
    )


def _row(field: str, value: Any, raw_text: str) -> str:
    css = QUOTES.get(field)
    if css and value:
        # A quote that is not in the raw text breaks the verbatim rule.
        cell = "<ul>" + "".join(
            f'<li><mark class="{css}">{escape(quote)}</mark>'
            + ("" if quote in raw_text else ' <span class="warn">원문에 없는 문장</span>')
            + "</li>"
            for quote in value
        ) + "</ul>"
    else:
        cell = _value(value)
    return f"<tr><th>{field}</th><td>{cell}</td></tr>"


def _title(job: dict[str, Any]) -> str:
    """The translated title, or the original when the job is stored without translation."""
    translation = job["translation"]
    return translation["title_ko"] if translation else job["extracted"]["title_ja"]


def _translation(translation: dict[str, Any]) -> str:
    summary = translation["summary_ko"]
    return (
        f"<h3>번역</h3><table>"
        f"<tr><th>summary_ko</th><td>{escape(summary['text'])}{_list(summary['points'])}</td></tr>"
        f"<tr><th>required_ko</th><td>{_list(translation['required_ko'])}</td></tr>"
        f"<tr><th>preferred_ko</th><td>{_list(translation['preferred_ko'])}</td></tr>"
        f"<tr><th>persona_ko</th><td>{_list(translation.get('persona_ko') or [])}</td></tr>"
        f"<tr><th>pay_ko</th><td>{_list(_pay_lines(translation.get('pay_ko') or {}))}</td></tr>"
        f"<tr><th>process_ko</th><td>{_value(translation['process_ko'])}</td></tr></table>"
    )


def _value(value: Any) -> str:
    if value is None or value == "unknown" or value == []:
        return f'<span class="unknown">{"unknown" if value == "unknown" else "없음"}</span>'
    if isinstance(value, list):
        return _list([" / ".join(item) if isinstance(item, list) else str(item) for item in value])
    return escape(str(value))


def _pay_lines(pay: dict[str, Any]) -> list[str]:
    lines = [pay.get(part) for part in ("fixed_overtime", "bonus", "retirement")]
    return [line for line in (*lines, *pay.get("examples", [])) if line]


def _list(items: list[str]) -> str:
    if not items:
        return '<span class="unknown">없음</span>'
    return "<ul>" + "".join(f"<li>{escape(item)}</li>" for item in items) + "</ul>"


def _highlight(text: str, extracted: dict[str, Any]) -> str:
    """The raw text with each quoted passage wrapped in a mark."""
    spans = []
    for field, css in QUOTES.items():
        for quote in extracted.get(field) or []:
            start = text.find(quote)
            if start >= 0:
                spans.append((start, start + len(quote), css))
    out, position = [], 0
    for start, end, css in sorted(spans):
        if start < position:  # overlaps the previous quote
            continue
        out.append(escape(text[position:start]))
        out.append(f'<mark class="{css}">{escape(text[start:end])}</mark>')
        position = end
    out.append(escape(text[position:]))
    return "".join(out)
