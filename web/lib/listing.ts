import type { JobSummary } from "./types";

export const PAGE_SIZE = 30;

/** A posting counts as new for this many days after it was posted. */
const NEW_FOR_DAYS = 7;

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
  "posted_at",
  "closes_at",
] as const satisfies readonly (keyof JobSummary)[];

export type JobListItem = Pick<JobSummary, (typeof LIST_ITEM_FIELDS)[number]>;

export function toListItem(job: JobSummary): JobListItem {
  return Object.fromEntries(
    LIST_ITEM_FIELDS.map((field) => [field, job[field]]),
  ) as JobListItem;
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
  const since = newSince(job);
  if (!since || !asOf) return false;
  const days = (Date.parse(asOf) - Date.parse(since)) / 86_400_000;
  return days >= 0 && days < NEW_FOR_DAYS;
}
