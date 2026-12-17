import type { MonthlyReport } from "@/lib/types";
import { formatDate, formatMonthDay } from "@/lib/format";
import { formatCount, formatMonth } from "@/lib/monthly";

/** The issue, its title, what it covers and the three things to remember. */
export function MonthlyHeader({ report }: { report: MonthlyReport }) {
  return (
    <div className="mx-auto flex max-w-280 flex-col gap-4 px-6 pt-12">
      <div className="font-mono text-[13px] tracking-[0.04em] text-accent">
        월간 리포트 · {formatMonth(report.month)}호
      </div>
      <h1 className="max-w-[860px] text-[32px] leading-[1.3] font-bold tracking-[-0.03em] sm:text-[44px]">
        {report.text.title}
      </h1>
      <p className="font-mono text-[13px] text-muted">
        열린 공고 {formatCount(report.open_count)} · 신규 공고{" "}
        {formatCount(report.new_count)} · {formatDate(report.start)}–
        {formatMonthDay(report.end)}
      </p>
      <div className="mt-2 flex flex-col gap-2.5 rounded-[14px] border border-line bg-wash p-6">
        <strong className="text-[15px]">세 줄 요약</strong>
        <ol className="flex list-decimal flex-col gap-2 pl-[22px] text-[17px]">
          {report.text.summary.map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ol>
      </div>
    </div>
  );
}
