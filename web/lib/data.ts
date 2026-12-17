import { readdir, readFile } from "node:fs/promises";
import path from "node:path";
import { cache } from "react";
import type { JobDetail, JobSummary, MonthlyReport, WeeklyReport } from "./types";

// konogoro-data is a separate private repository,
// checked out next to this one by default.
// Pages read it only at build time.
const DATA_DIR =
  process.env.KONOGORO_DATA_DIR ??
  path.resolve(process.cwd(), "../../konogoro-data");

// The stack dictionary lives in this repository, next to web/.
const STACK_DICTIONARY = path.resolve(process.cwd(), "../docs/stack.csv");

/** The families worth a place on a list row: they say what the work is written in. */
const HEADLINE_FAMILIES = ["language", "framework"];

/**
 * The technologies a list row names, as the extraction spells them.
 * The rest (Scrum, SQL, AWS) fill the row without telling postings apart.
 */
export const listHeadlineStack = cache(async (): Promise<Set<string>> => {
  const rows = (await readFile(STACK_DICTIONARY, "utf8")).trim().split("\n").slice(1);
  const names = new Set<string>();
  for (const row of rows) {
    // family,name,same_as: no field holds a comma or a quote.
    const [family, name, sameAs] = row.trim().split(",");
    if (HEADLINE_FAMILIES.includes(family)) names.add(sameAs || name);
  }
  return names;
});

async function readPublished<T>(relativePath: string): Promise<T> {
  const file = path.join(DATA_DIR, "published", relativePath);
  try {
    return JSON.parse(await readFile(file, "utf8")) as T;
  } catch (error) {
    throw new Error(
      `Cannot read ${file}. Run the collector's publish command, or set KONOGORO_DATA_DIR.`,
      { cause: error },
    );
  }
}

/** Newest posting first; postings without a posted date go last. */
function byPostedDesc(a: JobSummary, b: JobSummary): number {
  const key = (job: JobSummary) =>
    job.posted_at === "unknown" ? "" : job.posted_at;
  return key(b).localeCompare(key(a)) || a.job_id.localeCompare(b.job_id);
}

export const listJobs = cache(async (): Promise<JobSummary[]> => {
  const jobs = await readPublished<JobSummary[]>("jobs.json");
  return [...jobs].sort(byPostedDesc);
});

/** The list shows open postings only; closed ones keep their own page. */
export const listOpenJobs = cache(async (): Promise<JobSummary[]> =>
  (await listJobs()).filter((job) => job.status === "open"),
);

export const getJob = cache(
  (jobId: string): Promise<JobDetail> =>
    readPublished<JobDetail>(path.join("jobs", `${jobId}.json`)),
);

async function readReports<T>(kind: "weekly" | "monthly"): Promise<T[]> {
  const directory = path.join("reports", kind);
  const names = await readdir(path.join(DATA_DIR, "published", directory)).catch(
    () => [] as string[],
  );
  return Promise.all(
    names
      .filter((name) => name.endsWith(".json"))
      .map((name) => readPublished<T>(path.join(directory, name))),
  );
}

/** Newest week first. Empty until the first whole week has been collected. */
export const listWeeklyReports = cache(async (): Promise<WeeklyReport[]> => {
  const reports = await readReports<WeeklyReport>("weekly");
  return reports.sort((a, b) => b.start.localeCompare(a.start));
});

/** Newest month first. Empty until the first whole month has its text. */
export const listMonthlyReports = cache(async (): Promise<MonthlyReport[]> => {
  const reports = await readReports<MonthlyReport>("monthly");
  return reports.sort((a, b) => b.month.localeCompare(a.month));
});
