import type { JobSummary, WeeklyReport } from "@/lib/types";
import { engagementBreakdown, pickJobs, roleBreakdown } from "@/lib/report";
import { NewJobsTable } from "./NewJobsTable";
import { NotableChanges } from "./NotableChanges";
import { PastIssues } from "./PastIssues";
import { ReadArticles } from "./ReadArticles";
import { WeeklyHeader } from "./WeeklyHeader";
import { WeeklyNumbers } from "./WeeklyNumbers";

/** One weekly report: the home shows the newest, /weekly/<start>/ any. */
export function WeeklyReportView({
  report,
  reports,
  jobs,
}: {
  report: WeeklyReport;
  reports: WeeklyReport[];
  jobs: JobSummary[];
}) {
  const newJobs = pickJobs(jobs, report.new_job_ids);
  return (
    <div className="mx-auto flex max-w-280 flex-col gap-14 px-6 pt-14 pb-16">
      <section className="flex flex-col gap-6">
        <WeeklyHeader report={report} latest={report === reports[0]} />
        <WeeklyNumbers
          newCount={newJobs.length}
          newByRole={roleBreakdown(newJobs)}
          newByEngagement={engagementBreakdown(newJobs)}
          closedCount={report.closed_job_ids.length}
          notable={<NotableChanges changes={report.notable} />}
        />
      </section>
      <ReadArticles articles={report.articles ?? []} />
      <NewJobsTable jobs={newJobs} />
      <PastIssues reports={reports.filter((other) => other !== report)} />
    </div>
  );
}
