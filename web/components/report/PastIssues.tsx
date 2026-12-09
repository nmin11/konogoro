import Link from "next/link";
import type { WeeklyReport } from "@/lib/types";
import { formatWeek, weeklyPath, weeklySummary } from "@/lib/report";

/** The other weekly reports, newest first. Nothing while there is only one. */
export function PastIssues({ reports }: { reports: WeeklyReport[] }) {
  if (reports.length === 0) return null;
  return (
    <section className="flex flex-col gap-4">
      <h2 className="text-xl leading-[1.4] font-bold tracking-[-0.02em]">
        다른 주의 소식
      </h2>
      <ul className="flex flex-col border-t border-rule">
        {reports.map((report) => (
          <li key={report.start} className="border-b border-line">
            <Link
              href={weeklyPath(report)}
              className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1 py-3 no-underline"
            >
              <span className="font-medium">{formatWeek(report)}</span>
              <span className="font-mono text-[13px] text-muted">
                {weeklySummary(report)}
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
