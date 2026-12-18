import Link from "next/link";
import type { JobSummary, WeeklyReport } from "@/lib/types";
import {
  engagementBreakdown,
  formatWeek,
  pickJobs,
  roleBreakdown,
  weeklyPath,
} from "@/lib/report";
import { NewJobsTable } from "@/components/report/NewJobsTable";
import { NotableChanges } from "@/components/report/NotableChanges";
import { ReadArticles } from "@/components/report/ReadArticles";
import { WeeklyNumbers } from "@/components/report/WeeklyNumbers";

// The home shows the newest of the week's postings; the weekly page lists them all.
const SHOWN = 8;

/** The newest weekly report, as a part of the home under the monthly report. */
export function WeeklyNews({
  report,
  jobs,
}: {
  report: WeeklyReport;
  jobs: JobSummary[];
}) {
  const newJobs = pickJobs(jobs, report.new_job_ids);
  return (
    <div className="mx-auto flex max-w-280 flex-col gap-14 px-6 py-14">
      <section className="flex flex-col gap-6">
        <div className="flex flex-wrap items-baseline justify-between gap-3">
          <h2 className="text-[28px] leading-[1.35] font-bold tracking-[-0.02em]">
            이번 주 소식
          </h2>
          <span className="font-mono text-[13px] text-muted">
            주간 · {formatWeek(report)}
          </span>
        </div>
        <WeeklyNumbers
          newCount={newJobs.length}
          newByRole={roleBreakdown(newJobs)}
          newByEngagement={engagementBreakdown(newJobs)}
          closedCount={report.closed_job_ids.length}
          notable={<NotableChanges changes={report.notable} />}
        />
      </section>
      <ReadArticles articles={report.articles ?? []} />
      <div className="flex flex-col gap-4">
        <NewJobsTable jobs={newJobs.slice(0, SHOWN)} />
        {newJobs.length > SHOWN && (
          <Link href={weeklyPath(report)} className="self-start font-medium">
            이번 주 새 공고 {newJobs.length}건 모두 보기 →
          </Link>
        )}
      </div>
    </div>
  );
}
