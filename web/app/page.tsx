import Link from "next/link";
import { HomeView } from "@/components/home/HomeView";
import { WeeklyReportView } from "@/components/report/WeeklyReportView";
import { listJobs, listMonthlyReports, listWeeklyReports } from "@/lib/data";

// The home leads with the newest monthly report and keeps the week below it.
// Until the first monthly report is out, it is the newest weekly report.
export default async function HomePage() {
  const [monthly] = await listMonthlyReports();
  const weekly = await listWeeklyReports();
  if (monthly) {
    return <HomeView monthly={monthly} weekly={weekly[0]} jobs={await listJobs()} />;
  }
  if (weekly.length === 0) {
    return (
      <p className="mx-auto max-w-280 px-6 py-14 text-muted">
        첫 주간 소식을 준비하고 있습니다. <Link href="/jobs/">공고 보기 →</Link>
      </p>
    );
  }
  return (
    <WeeklyReportView report={weekly[0]} reports={weekly} jobs={await listJobs()} />
  );
}
