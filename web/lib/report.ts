import { companyName } from "./format";
import { ENGAGEMENT_LABEL, ROLE_LABEL } from "./labels";
import type { Engagement, JobSummary, NotableChange, Role, WeeklyReport } from "./types";

export const SITE_URL = "https://konogoro.com";

export function formatWeek(report: Pick<WeeklyReport, "start" | "end">): string {
  const day = (isoDate: string) =>
    `${Number(isoDate.slice(5, 7))}월 ${Number(isoDate.slice(8, 10))}일`;
  return `${day(report.start)} – ${day(report.end)}`;
}

export function weeklyPath(report: Pick<WeeklyReport, "start">): string {
  return `/weekly/${report.start}/`;
}

/** The postings a report names, in its order. One no longer published is skipped. */
export function pickJobs(jobs: JobSummary[], jobIds: string[]): JobSummary[] {
  const byId = new Map(jobs.map((job) => [job.job_id, job]));
  return jobIds.flatMap((jobId) => byId.get(jobId) ?? []);
}

/** Postings by role, most first; roles with the same count keep the order of the labels. */
export function roleBreakdown(
  jobs: Pick<JobSummary, "role">[],
): { label: string; count: number }[] {
  return (Object.keys(ROLE_LABEL) as Role[])
    .map((role) => ({
      label: ROLE_LABEL[role],
      count: jobs.filter((job) => job.role === role).length,
    }))
    .filter(({ count }) => count > 0)
    .sort((a, b) => b.count - a.count);
}

/** Postings by whose work they do, in a fixed order; "미상" gathers the ones that do not say. */
export function engagementBreakdown(
  jobs: Pick<JobSummary, "engagement">[],
): { label: string; count: number }[] {
  const order: Engagement[] = ["in_house", "contracted", "onsite", "unknown"];
  return order
    .map((engagement) => ({
      label: engagement === "unknown" ? "미상" : ENGAGEMENT_LABEL[engagement],
      count: jobs.filter((job) => (job.engagement ?? "unknown") === engagement)
        .length,
    }))
    .filter(({ count }) => count > 0);
}

export function notableText(change: NotableChange): string {
  switch (change.kind) {
    case "posted_together":
      return `${companyName(change.company)} 공고 ${change.count}건 동시 게시`;
    case "salary_changed": {
      const directions = [
        change.raised > 0 ? `인상 ${change.raised}건` : null,
        change.lowered > 0 ? `인하 ${change.lowered}건` : null,
      ].filter(Boolean);
      const detail = directions.length > 0 ? ` (${directions.join(", ")})` : "";
      return `연봉이 바뀐 공고 ${change.count}건${detail}`;
    }
    case "role_share":
      return `${ROLE_LABEL[change.role]} 비중 ${change.share}% (지난주 ${change.previous}%)`;
    case "japanese":
      return (
        `일본어 비즈니스 이상 요구 ${change.business}% (지난주 ${change.business_previous}%), ` +
        `일본어 불필요 ${change.not_needed}건`
      );
  }
}

/** One line for the feed and the page description. */
export function weeklySummary(report: WeeklyReport): string {
  return `새로 올라온 공고 ${report.new_job_ids.length}건, 마감된 공고 ${report.closed_job_ids.length}건`;
}
