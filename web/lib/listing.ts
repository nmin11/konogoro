import type { JobSummary } from "./types";

export const PAGE_SIZE = 30;

/** A posting counts as new for this many days after it was posted. */
const NEW_FOR_DAYS = 7;

/** A reopening or a change is marked on the posting for this many days. */
const CHANGED_FOR_DAYS = 30;

export function pageCount(total: number): number {
  return Math.max(1, Math.ceil(total / PAGE_SIZE));
}

export function pageOf<T>(items: T[], page: number): T[] {
  return items.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);
}

/**
 * What the list screen needs of a posting: the row, the filters and the sort.
 * The whole list goes to the browser, so everything else stays behind.
 */
const LIST_ITEM_FIELDS = [
  "job_id",
  "status",
  "company",
  "company_category",
  "first_seen_at",
  "baseline",
  "language",
  "title_ko",
  "title_ja",
  "role",
  "stack_required",
  "stack_any_of",
  "japanese_level",
  "jlpt_min",
  "language_either",
  "salary_min",
  "salary_max",
  "salary_monthly_min",
  "salary_monthly_max",
  "location",
  "remote",
  "employment_type",
  "engagement",
  "posted_at",
  "closes_at",
  "reopened_at",
  "salary_changed_at",
  "japanese_changed_at",
] as const satisfies readonly (keyof JobSummary)[];

export type JobListItem = Pick<JobSummary, (typeof LIST_ITEM_FIELDS)[number]> & {
  headline_stack: string[];
};

const HEADLINE_LIMIT = 5;

/** headline holds the technologies worth naming on a row. */
export function toListItem(job: JobSummary, headline: Set<string>): JobListItem {
  return {
    ...(Object.fromEntries(
      LIST_ITEM_FIELDS.map((field) => [field, job[field]]),
    ) as Pick<JobSummary, (typeof LIST_ITEM_FIELDS)[number]>),
    headline_stack: job.stack_required
      .filter((name) => headline.has(name))
      .slice(0, HEADLINE_LIMIT),
  };
}

/** The day of the latest collection run that found a posting. */
export function lastCollectedAt(
  jobs: Pick<JobSummary, "first_seen_at">[],
): string | null {
  return jobs.map((job) => job.first_seen_at).sort().at(-1) ?? null;
}

/**
 * The day a posting went up: its posted date, else the day the collector first saw it.
 * A baseline posting was already open when it was first seen,
 * so that day says nothing (docs/schema.md, 게시일).
 */
export function newSince(job: {
  posted_at: string;
  first_seen_at: string;
  baseline: boolean;
}): string | null {
  if (job.posted_at !== "unknown") return job.posted_at;
  return job.baseline ? null : job.first_seen_at;
}

export function isNewPosting(
  job: Parameters<typeof newSince>[0],
  asOf: string | null,
): boolean {
  const days = daysBetween(newSince(job), asOf);
  return days !== null && days >= 0 && days < NEW_FOR_DAYS;
}

function daysBetween(since: string | null, asOf: string | null): number | null {
  if (!since || !asOf) return null;
  return (Date.parse(asOf) - Date.parse(since)) / 86_400_000;
}

export type RecentChange = "reopened" | "salary" | "japanese";

/** What happened to a posting lately, for the labels next to its title. */
export function recentChanges(
  job: Pick<
    JobSummary,
    "reopened_at" | "salary_changed_at" | "japanese_changed_at"
  >,
  asOf: string | null,
): RecentChange[] {
  const dates: [RecentChange, string | null][] = [
    ["reopened", job.reopened_at],
    ["salary", job.salary_changed_at],
    ["japanese", job.japanese_changed_at],
  ];
  // asOf is the last day a new posting turned up, and a change can be later than that.
  return dates
    .filter(([, date]) => {
      const days = daysBetween(date, asOf);
      return days !== null && days < CHANGED_FOR_DAYS;
    })
    .map(([change]) => change);
}
