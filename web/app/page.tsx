import Link from "next/link";
import { WeeklyReportView } from "@/components/report/WeeklyReportView";
import { listJobs, listWeeklyReports } from "@/lib/data";

// The home of the canvas leads with the monthly report, which comes in W7.
// Until then it is the newest weekly report.
export default async function HomePage() {
  const reports = await listWeeklyReports();
  if (reports.length === 0) {
    return (
      <p className="mx-auto max-w-280 px-6 py-14 text-muted">
        첫 주간 소식을 준비하고 있습니다. <Link href="/jobs/">공고 보기 →</Link>
      </p>
    );
  }
  return (
    <WeeklyReportView
      report={reports[0]}
      reports={reports}
      jobs={await listJobs()}
    />
  );
}
