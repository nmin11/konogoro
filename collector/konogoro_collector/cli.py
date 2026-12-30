"""Command line entry point.

    uv run python -m konogoro_collector.cli collect --data-dir ../../konogoro-data
    uv run python -m konogoro_collector.cli collect-articles --data-dir ../../konogoro-data
    uv run python -m konogoro_collector.cli extract --data-dir ../../konogoro-data
    uv run python -m konogoro_collector.cli backfill --data-dir ../../konogoro-data
    uv run python -m konogoro_collector.cli tidy --data-dir ../../konogoro-data
    uv run python -m konogoro_collector.cli translate-titles --data-dir ../../konogoro-data
    uv run python -m konogoro_collector.cli review --data-dir ../../konogoro-data
    uv run python -m konogoro_collector.cli publish --data-dir ../../konogoro-data
    uv run python -m konogoro_collector.cli draft-monthly --month 2026-12 --data-dir ../../konogoro-data

collect and collect-articles need no credentials. extract, backfill, translate-titles and draft-monthly run through the local Claude Code CLI.
"""

import argparse
import logging
import os
import sys
import tomllib
from datetime import datetime, timezone
from pathlib import Path

from .adapters.files import FileJobStore, FileRawStore
from .core.models import Target

COLLECTOR_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = COLLECTOR_DIR.parent
TARGETS_PATH = COLLECTOR_DIR / "targets.toml"
JOB_SCHEMA_PATH = REPO_DIR / "schema" / "job.schema.json"
DEFINITION_PATH = REPO_DIR / "docs" / "schema.md"
COMPANIES_PATH = REPO_DIR / "docs" / "companies.csv"
STACK_PATH = REPO_DIR / "docs" / "stack.csv"
EXCLUDED_SITES_PATH = REPO_DIR / "docs" / "excluded_sites.csv"


def load_targets(path: Path) -> list[Target]:
    """targets.toml has one array of tables per source; company is common,
    every other key is passed to the source as an option."""
    tables = tomllib.loads(path.read_text(encoding="utf-8"))
    return [
        Target(
            company=entry["company"],
            source=source,
            options={key: value for key, value in entry.items() if key != "company"},
        )
        for source, entries in tables.items()
        for entry in entries
    ]


def read_raws(args: argparse.Namespace) -> list:
    """The collected postings of every source, or of the one asked for."""
    store = FileRawStore(args.data_dir)
    names = [args.source] if args.source else store.sources()
    return [raw for name in names for raw in store.read_all(name)]


def run_collect(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    from .adapters.http import PoliteClient
    from .core.collect import collect
    from .sources.axol import AxolSource
    from .sources.forkwell import ForkwellSource
    from .sources.green import GreenSource
    from .sources.greenhouse import GreenhouseSource
    from .sources.herp import HerpSource
    from .sources.hrmos import HrmosSource
    from .sources.japandev import JapanDevSource
    from .sources.lever import LeverSource
    from .sources.lycorp import LycorpSource
    from .sources.recruit import RecruitSource
    from .sources.sakura import SakuraSource
    from .sources.talentio import TalentioSource
    from .sources.workable import WorkableSource

    targets = load_targets(TARGETS_PATH)
    if args.company:
        targets = [target for target in targets if target.company == args.company]
        if not targets:
            parser.error(f"no target named {args.company!r}")

    client = PoliteClient()
    try:
        sources = {
            source.name: source(client)
            for source in (
                AxolSource,
                ForkwellSource,
                GreenSource,
                GreenhouseSource,
                HerpSource,
                HrmosSource,
                JapanDevSource,
                LeverSource,
                LycorpSource,
                RecruitSource,
                SakuraSource,
                TalentioSource,
                WorkableSource,
            )
        }
        if unknown := sorted({target.source for target in targets} - sources.keys()):
            parser.error(f"targets.toml names sources without a collector: {unknown}")
        return collect(targets, sources, FileRawStore(args.data_dir), limit=args.limit)
    finally:
        client.close()


def run_collect_articles(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    from .adapters.article_files import FileArticleStore
    from .adapters.http import PoliteClient
    from .core.articles import collect_articles
    from .sources.hatena import HatenaSource

    client = PoliteClient()
    try:
        return collect_articles([HatenaSource(client)], FileArticleStore(args.data_dir))
    finally:
        client.close()


def run_extract(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    from .adapters.changes import FileChangeLog
    from .adapters.claude_code import ClaudeCodeExtractor
    from .adapters.definition import read_sections
    from .adapters.schema import JobSchemaValidator, load_job_schema, model_output_schema
    from .adapters.stack_dictionary import read_stack_dictionary
    from .core.extract import extract_jobs
    from .core.prompt import build_system_prompt
    from .sources.disclosure import FACTS_ONLY

    raws = read_raws(args)
    if args.ids_file:
        wanted = [line.strip() for line in args.ids_file.read_text(encoding="utf-8").splitlines()]
        wanted = [line for line in wanted if line and not line.startswith("#")]
        known = {raw.source_id for raw in raws}
        if unknown := [source_id for source_id in wanted if source_id not in known]:
            parser.error(f"not collected: {unknown}")
        raws = [raw for raw in raws if raw.source_id in wanted]
    raws = sorted(raws, key=lambda raw: raw.posted_at or raw.first_seen_at, reverse=True)

    job_schema = load_job_schema(JOB_SCHEMA_PATH)
    system_prompt = build_system_prompt(
        read_sections(DEFINITION_PATH), read_stack_dictionary(STACK_PATH)
    )
    output_schema = model_output_schema(job_schema)
    failures = extract_jobs(
        raws,
        ClaudeCodeExtractor(
            system_prompt,
            output_schema,
            model_output_schema(job_schema, translate=False),
            model=args.model,
        ),
        FileJobStore(args.data_dir),
        JobSchemaValidator(job_schema),
        now=lambda: datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        force=args.force,
        changes=FileChangeLog(args.data_dir),
        facts_only=FACTS_ONLY,
        limit=args.limit,
    )
    run_tidy(args, parser)
    return failures + run_translate_titles(args, parser)


def run_backfill(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    from concurrent.futures import ThreadPoolExecutor

    from .adapters.claude_code import ClaudeCodeExtractor
    from .adapters.definition import read_subsections
    from .adapters.schema import JobSchemaValidator, load_job_schema, model_output_schema
    from .core.backfill import ADDED_TRANSLATION, ASKED_SECTIONS, backfill_jobs
    from .core.prompt import build_quotes_prompt

    raws = sorted(read_raws(args), key=lambda raw: raw.posted_at or raw.first_seen_at, reverse=True)
    job_schema = load_job_schema(JOB_SCHEMA_PATH)
    asked_schema = model_output_schema(job_schema, translated=(ADDED_TRANSLATION,))
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        return backfill_jobs(
            raws,
            ClaudeCodeExtractor(
                build_quotes_prompt(read_subsections(DEFINITION_PATH, ASKED_SECTIONS)),
                asked_schema,
                asked_schema,
                model=args.model,
            ),
            FileJobStore(args.data_dir),
            JobSchemaValidator(job_schema),
            limit=args.limit,
            ask_all=pool.map,
        )


def run_tidy(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    from .adapters.aliases import read_aliases
    from .core.tidy import tidy_jobs

    tidy_jobs(FileJobStore(args.data_dir), read_aliases(args.data_dir))
    return 0


def run_translate_titles(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    """Translates the titles of the articles the weekly reports may name. extract does this when it ends."""
    from .adapters.article_files import FileArticleStore
    from .adapters.article_titles import add_article_titles, read_article_titles
    from .adapters.claude_code import ClaudeCodeWriter
    from .adapters.excluded_sites import read_excluded_sites
    from .adapters.files import JST
    from .core.article_titles import TITLES_SCHEMA, TRANSLATOR_PROMPT, titles_wanted, translate_titles
    from .core.ports import ExtractionError

    wanted = titles_wanted(
        FileArticleStore(args.data_dir).read_all(),
        datetime.now(JST).date(),
        read_excluded_sites(EXCLUDED_SITES_PATH),
        read_article_titles(args.data_dir),
    )
    if not wanted:
        return 0
    writer = ClaudeCodeWriter(TRANSLATOR_PROMPT, TITLES_SCHEMA, model=args.model)
    try:
        done = translate_titles(wanted, writer.write)
    except ExtractionError as error:
        print(f"article titles not translated: {error}")
        return 1
    add_article_titles(args.data_dir, done)
    print(f"article titles: {len(done)} translated of {len(wanted)}")
    return len(wanted) - len(done)


def run_review(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    from .adapters.review import render_review
    from .core.extract import job_id_for

    jobs = FileJobStore(args.data_dir)
    pairs = [
        (raw, job)
        for raw in read_raws(args)
        if (job := jobs.load(job_id_for(raw))) is not None
    ]
    path = args.data_dir / "review" / "index.html"
    path.parent.mkdir(exist_ok=True)
    path.write_text(render_review(pairs), encoding="utf-8")
    print(f"{len(pairs)} postings: {path}")
    return 0


def run_publish(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    from .adapters.article_files import FileArticleStore
    from .adapters.article_titles import read_article_titles, with_korean_titles
    from .adapters.changes import FileChangeLog
    from .adapters.companies import read_companies
    from .adapters.duplicates import read_duplicates
    from .adapters.excluded_sites import read_excluded_sites
    from .adapters.files import JST, FilePublishedStore
    from .adapters.monthly_texts import read_monthly_texts
    from .core.publish import publish_jobs
    from .sources.disclosure import BOARDS, FACTS_ONLY

    return publish_jobs(
        read_raws(args),
        FileJobStore(args.data_dir),
        read_companies(COMPANIES_PATH),
        FilePublishedStore(args.data_dir),
        today=datetime.now(JST).date(),
        duplicates=read_duplicates(args.data_dir),
        changes=FileChangeLog(args.data_dir).read(),
        facts_only=FACTS_ONLY,
        boards=BOARDS,
        monthly_texts=read_monthly_texts(args.data_dir),
        articles=with_korean_titles(
            FileArticleStore(args.data_dir).read_all(), read_article_titles(args.data_dir)
        ),
        excluded_sites=read_excluded_sites(EXCLUDED_SITES_PATH),
    )


def run_draft_monthly(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    """Counts the month from the list as last published, so run publish first.
    The month need not have ended: a draft of the month so far shows what the report will say.
    The draft also lists the month's most read articles, whose titles are then translated."""
    from datetime import date

    from .adapters.article_files import FileArticleStore
    from .adapters.claude_code import ClaudeCodeWriter
    from .adapters.excluded_sites import read_excluded_sites
    from .adapters.files import FilePublishedStore
    from .adapters.monthly_texts import has_monthly_text, write_monthly_text
    from .core.monthly import article_candidates, monthly_report
    from .core.monthly_text import TEXT_SCHEMA, WRITER_PROMPT, text_errors
    from .core.ports import ExtractionError
    from .sources.disclosure import BOARDS

    try:
        first = date.fromisoformat(f"{args.month}-01")
    except ValueError:
        parser.error(f"--month takes a month like 2026-12, not {args.month!r}")
    if has_monthly_text(args.data_dir, args.month) and not args.force:
        parser.error(f"{args.month} already has text; --force writes over it")

    index = FilePublishedStore(args.data_dir).index()
    numbers = monthly_report(
        index, first, BOARDS, min(summary["first_seen_at"] for summary in index)
    )
    try:
        text = ClaudeCodeWriter(WRITER_PROMPT, TEXT_SCHEMA, model=args.model).write(numbers)
    except ExtractionError as error:
        print(f"no draft: {error}")
        return 1
    text["articles"] = [
        {"url": article["url"], "title": article["title"]}
        for article in article_candidates(
            FileArticleStore(args.data_dir).read_all(),
            first,
            read_excluded_sites(EXCLUDED_SITES_PATH),
        )
    ]
    path = write_monthly_text(args.data_dir, args.month, text)
    for error in text_errors(text):
        print(f"to fix by hand: {error}")
    print(f"draft written to {path}; check it against the numbers before publishing")
    print(f"articles: {len(text['articles'])} candidates listed; keep about five")
    return run_translate_titles(args, parser)


def main() -> int:
    parser = argparse.ArgumentParser(prog="konogoro_collector.cli")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--data-dir",
        type=Path,
        default=os.environ.get("KONOGORO_DATA_DIR"),
        help="path to the konogoro-data checkout (or set KONOGORO_DATA_DIR)",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    collect = commands.add_parser("collect", parents=[common], help="fetch raw posting text")
    collect.add_argument("--company", help="collect only this company")
    collect.add_argument("--limit", type=int, help="fetch at most this many postings per company")
    collect.set_defaults(run=run_collect)

    articles = commands.add_parser(
        "collect-articles",
        parents=[common],
        help="note the articles developers are reading, with their bookmark counts",
    )
    articles.set_defaults(run=run_collect_articles)

    extract = commands.add_parser(
        "extract", parents=[common], help="extract and translate collected postings"
    )
    extract.add_argument("--source", help="read only this source (default: every source)")
    extract.add_argument("--ids-file", type=Path, help="file listing the source ids to extract")
    extract.add_argument("--limit", type=int, help="extract at most this many postings, not counting those already done")
    extract.add_argument("--model", default="opus", help="Claude Code model to use (default: opus)")
    extract.add_argument("--force", action="store_true", help="redo postings already extracted")
    extract.set_defaults(run=run_extract)

    backfill = commands.add_parser(
        "backfill",
        parents=[common],
        help="fill in the fields the current schema added, in jobs of the previous one",
    )
    backfill.add_argument("--source", help="read only this source (default: every source)")
    backfill.add_argument("--limit", type=int, help="fill in at most this many jobs")
    backfill.add_argument("--model", default="sonnet", help="Claude Code model to use (default: sonnet)")
    backfill.add_argument("--workers", type=int, default=4, help="postings asked about at a time (default: 4)")
    backfill.set_defaults(run=run_backfill)

    titles = commands.add_parser(
        "translate-titles",
        parents=[common],
        help="translate the titles of the articles the reports may name; extract does this when it ends",
    )
    titles.add_argument("--model", default="opus", help="Claude Code model to use (default: opus)")
    titles.set_defaults(run=run_translate_titles)

    review = commands.add_parser(
        "review", parents=[common], help="write a page comparing raw text and extraction"
    )
    review.add_argument("--source", help="read only this source (default: every source)")
    review.set_defaults(run=run_review)

    tidy = commands.add_parser(
        "tidy",
        parents=[common],
        help="apply aliases.csv to extracted jobs; extract does this when it ends",
    )
    tidy.set_defaults(run=run_tidy)

    publish = commands.add_parser(
        "publish", parents=[common], help="write the JSON the site reads, without raw text"
    )
    publish.add_argument("--source", help="read only this source (default: every source)")
    publish.set_defaults(run=run_publish)

    draft = commands.add_parser(
        "draft-monthly",
        parents=[common],
        help="draft the text of a monthly report from its numbers, for a person to check",
    )
    draft.add_argument("--month", required=True, help="the month to write about, like 2026-12")
    draft.add_argument("--model", default="opus", help="Claude Code model to use (default: opus)")
    draft.add_argument("--force", action="store_true", help="write over text already there")
    draft.set_defaults(run=run_draft_monthly)

    args = parser.parse_args()
    if args.data_dir is None:
        parser.error("--data-dir or KONOGORO_DATA_DIR is required")
    if not args.data_dir.is_dir():
        parser.error(f"data dir does not exist: {args.data_dir}")

    logging.basicConfig(level=logging.WARNING, format="  %(levelname)s: %(message)s")
    return 1 if args.run(args, parser) else 0


if __name__ == "__main__":
    sys.exit(main())
