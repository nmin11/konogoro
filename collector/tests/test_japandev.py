"""Japan Dev keeps a closed posting on its sitemap and says so only on the page.
Pages here are hand-written in the shape Japan Dev serves; real postings are never committed."""

import json
from datetime import datetime, timezone

import pytest

from konogoro_collector.adapters.files import FileRawStore
from konogoro_collector.core.collect import collect
from konogoro_collector.core.models import Target
from konogoro_collector.core.ports import NotWanted, SourceError
from konogoro_collector.sources import japandev

INDEX = """<sitemapindex><sitemap>
<loc>https://japan-dev.com/cdn/sitemaps/sitemap.xml</loc>
</sitemap></sitemapindex>"""

SITEMAP = """<urlset>
<url><loc>https://japan-dev.com/blog/ a-post</loc><lastmod>2026-12-01</lastmod></url>
<url><loc>https://japan-dev.com/companies/acme</loc></url>
<url><loc>https://japan-dev.com/jobs/acme/acme-backend-engineer-ab12cd </loc><lastmod>2026-12-01</lastmod></url>
<url><loc>https://japan-dev.com/jobs/beta/beta-sre-zz99yy</loc></url>
</urlset>"""

ACME = "https://japan-dev.com/jobs/acme/acme-backend-engineer-ab12cd"
BETA = "https://japan-dev.com/jobs/beta/beta-sre-zz99yy"


def page(title="Backend Engineer", company="Acme", closed=False, body="<p>Build the API.</p>") -> str:
    posting = {"@type": "JobPosting", "title": title, "datePosted": "2026-11-09"}
    notice = '<div class="closed-job-notice">This job is closed.</div>' if closed else ""
    return f"""<html><head>
<style>.closed-job-notice[data-v-1]{{color:red}}</style>
<script type="application/ld+json">{json.dumps(posting)}</script></head><body><main>
<a class="job-logo__company-name link">{company}</a><div class="job-logo__location">Tokyo</div>
<h1 class="job-detail__job-name">{title}</h1>
<ul class="job-detail__summary-list">
<li><span>Tokyo</span></li><li class="job-detail__remote"><span>Partial Remote</span></li>
<li><span>Full-time</span></li><li><span>November 25, 2026</span></li></ul>
{notice}
<div class="job-detail-tag-list"><div class="main">
<div class="muted-header conditions">Conditions</div>
<div class="job-detail-tag-list__tag-desc">¥ <span>6M</span> ~ ¥ <span>9M</span> /yr</div>
<div class="job-detail-tag-list__tag-desc">Apply from <strong>Anywhere</strong> 👍</div>
<div class="requirement muted-header"><span>(No visa sponsorship from overseas)</span></div></div>
<div class="language-box"><div class="muted-header requirements">Requirements</div>
<div class="job-detail-tag-list__tag-desc bold">Language Requirements</div>
<div class="language-box__requirements"><div class="requirement">Japanese: <span>Conversational</span></div>
<div class="requirement english-requirement">English: Business Level</div></div></div>
<div class="career-box"><div class="job-detail-tag-list__tag-desc bold">Minimum Experience</div>
<div class="language-box__requirements"><div class="requirement">Senior or above</div></div></div></div>
<div class="job-detail-mobile-conditions"><div>Japanese: Conversational+</div></div>
<div class="job-detail-main-content"><div class="body"><div>{body}
<p><strong>Requirements</strong></p><ul><li>Go</li><li>日本語日常会話レベル必須</li></ul></div></div>
<ul class="technology-list"><li class="technology-list__technology">
<a>Go <span class="sr-only">jobs</span></a></li></ul></div>
<div class="related-jobs">Another job ¥20M</div></main></body></html>"""


def test_a_posting_keeps_the_conditions_beside_the_body_and_the_day_it_was_posted():
    posting = japandev.parse_posting(page())
    assert (posting.title, posting.company, posting.posted_at) == ("Backend Engineer", "Acme", "2026-11-09")
    assert posting.text == (
        "# Backend Engineer\n\n"
        "## Company\n\nAcme\n\n"
        "## Location\n\nTokyo\n\n"
        "## Remote\n\nPartial Remote\n\n"
        "## Employment type\n\nFull-time\n\n"
        "## Conditions\n\n- ¥6M ~ ¥9M /yr\n- Apply from Anywhere\n- (No visa sponsorship from overseas)\n\n"
        "## Language requirements\n\n- Japanese: Conversational\n- English: Business Level\n\n"
        "## Minimum experience\n\nSenior or above\n\n"
        "## Tags\n\nGo\n\n"
        "## Description\n\nBuild the API.\n\nRequirements\n\n- Go\n- 日本語日常会話レベル必須\n"
    )


def test_a_closed_page_and_an_unknown_page_are_told_apart():
    with pytest.raises(NotWanted):
        japandev.parse_posting(page(closed=True))
    with pytest.raises(NotWanted):
        japandev.parse_posting(page(), since="2026-12-01")
    assert japandev.parse_posting(page(), since="2026-11-09").posted_at == "2026-11-09"
    with pytest.raises(SourceError):
        japandev.parse_posting("<html><body>Just a moment...</body></html>")


class Pages:
    def __init__(self, pages):
        self.pages = pages
        self.requested = []

    def get(self, url):
        self.requested.append(url)
        return self.pages[url]


def test_a_collected_posting_that_closes_on_its_page_is_recorded_as_closed(tmp_path):
    """The sitemap goes on listing it, so only the page can say."""
    pages = Pages(
        {
            japandev.SITEMAP_URL: INDEX,
            "https://japan-dev.com/cdn/sitemaps/sitemap.xml": SITEMAP,
            ACME: page(),
            BETA: page(title="SRE", company="Beta"),
        }
    )
    target = Target("Japan Dev", "japandev", {"since": "2026-01-01"})
    lines = []

    def run(day):
        store = FileRawStore(tmp_path, clock=lambda: datetime(2026, 12, day, tzinfo=timezone.utc))
        return collect([target], {"japandev": japandev.JapanDevSource(pages)}, store, report=lines.append)

    assert run(10) == 0
    assert lines[-1] == "Japan Dev: listed 2; new 2"

    pages.pages[BETA] = page(title="SRE", company="Beta", closed=True)
    for day in (11, 12, 13):
        assert run(day) == 0
    raws = {raw.source_id: raw for raw in FileRawStore(tmp_path).read_all("japandev")}
    assert raws["beta-sre-zz99yy"].closed_at == "2026-12-11"
    assert raws["acme-backend-engineer-ab12cd"].closed_at is None

    pages.requested.clear()
    assert run(14) == 0
    assert BETA not in pages.requested
