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

/** Page 1 lives at /jobs/, the rest at /jobs/page/<n>/. */
export function pageHref(page: number): string {
  return page === 1 ? "/jobs/" : `/jobs/page/${page}/`;
}

/** The day of the latest collection run that found a posting. */
export function lastCollectedAt(jobs: JobSummary[]): string | null {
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
