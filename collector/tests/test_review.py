from konogoro_collector.adapters.review import render_review
from konogoro_collector.core.models import RawPosting

RAW = RawPosting(
    source="hrmos",
    source_id="acme-1",
    company="Acme",
    url="https://example.com/acme-1",
    title="t",
    posted_at="2026-03-24",
    first_seen_at="2026-11-29",
    fetched_at="2026-11-29T07:00:00Z",
    raw_sha256="a" * 64,
    text="必須: 日本語ビジネスレベル <b>\n英語: TOEIC700点以上",
)


def job(**extracted):
    return {
        "job_id": "hrmos-acme-1",
        "company": "Acme",
        "extraction_model": "model-a",
        "extracted": {"title_ja": "エンジニア", "role": "backend", **extracted},
        "translation": {
            "title_ko": "엔지니어",
            "summary_ko": {"text": "요약", "points": ["하나"]},
            "required_ko": ["일본어"],
            "preferred_ko": [],
            "process_ko": None,
        },
    }


def test_quotes_are_highlighted_in_the_raw_text():
    page = render_review([(RAW, job(japanese_source_text=["日本語ビジネスレベル"]))])

    assert '必須: <mark class="ja">日本語ビジネスレベル</mark> &lt;b&gt;' in page


def test_only_a_quote_missing_from_the_raw_text_is_flagged():
    missing = render_review([(RAW, job(english_source_text=["TOEIC 700"]))])
    verbatim = render_review([(RAW, job(english_source_text=["英語: TOEIC700点以上"]))])

    assert "원문에 없는 문장" in missing
    assert "원문에 없는 문장" not in verbatim


def test_a_job_without_translation_shows_its_original_title_and_values():
    page = render_review([(RAW, {**job(), "translation": None})])

    assert "<h2>1. エンジニア</h2>" in page
    assert "backend" in page
    assert "번역" not in page
