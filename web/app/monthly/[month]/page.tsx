import type { Metadata } from "next";
import Link from "next/link";
import { MonthlyReportView } from "@/components/monthly/MonthlyReportView";
import { listMonthlyReports } from "@/lib/data";
import { formatMonth, monthlySummary } from "@/lib/monthly";

type Props = { params: Promise<{ month: string }> };

export const dynamicParams = false;

// A static export refuses a route with no page at all,
// so until the first issue is out this one page stands in for it.
const NOT_YET = "soon";

export async function generateStaticParams() {
  const reports = await listMonthlyReports();
  return reports.length > 0
    ? reports.map(({ month }) => ({ month }))
    : [{ month: NOT_YET }];
}

async function findReport(params: Props["params"]) {
  const { month } = await params;
  const reports = await listMonthlyReports();
  const index = reports.findIndex((report) => report.month === month);
  // Newest first, so the issue before is the next one.
  // No report for the stand-in page.
  return index < 0
    ? { report: undefined, previous: undefined }
    : { report: reports[index], previous: reports[index + 1] };
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { report } = await findReport(params);
  if (!report) return { title: "월간 리포트" };
  return {
    title: `월간 리포트 ${formatMonth(report.month)}호 · ${report.text.title}`,
    description: monthlySummary(report),
  };
}

export default async function MonthlyReportPage({ params }: Props) {
  const { report, previous } = await findReport(params);
  if (!report) {
    return (
      <p className="mx-auto max-w-280 px-6 py-14 text-muted">
        첫 월간 리포트를 준비하고 있습니다. <Link href="/">주간 소식 보기 →</Link>
      </p>
    );
  }
  return <MonthlyReportView report={report} previous={previous} />;
}
