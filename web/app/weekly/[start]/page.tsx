import type { Metadata } from "next";
import { WeeklyReportView } from "@/components/report/WeeklyReportView";
import { listJobs, listWeeklyReports } from "@/lib/data";
import { formatWeek, weeklySummary } from "@/lib/report";

type Props = { params: Promise<{ start: string }> };

export const dynamicParams = false;

export async function generateStaticParams() {
  return (await listWeeklyReports()).map(({ start }) => ({ start }));
}

async function findReport(params: Props["params"]) {
  const { start } = await params;
  const reports = await listWeeklyReports();
  return { reports, report: reports.find((report) => report.start === start)! };
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { report } = await findReport(params);
  return {
    title: `주간 소식 ${formatWeek(report)}`,
    description: weeklySummary(report),
  };
}

export default async function WeeklyReportPage({ params }: Props) {
  const { report, reports } = await findReport(params);
  return (
    <WeeklyReportView report={report} reports={reports} jobs={await listJobs()} />
  );
}
