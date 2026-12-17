import Link from "next/link";
import type { MonthlyReport } from "@/lib/types";
import { monthlyPath } from "@/lib/monthly";

/** The three things to remember from the month, beside the stack chart. */
export function MonthlySummary({ report }: { report: MonthlyReport }) {
  return (
    <div className="flex flex-[1_1_300px] flex-col gap-4">
      <h2 className="text-xl leading-[1.4] font-bold tracking-[-0.02em]">
        이번 달 세 줄 요약
      </h2>
      <ol className="flex flex-col border-b border-line">
        {report.text.summary.map((line, index) => (
          <li
            key={line}
            className={`flex gap-3 border-t py-4 ${index === 0 ? "border-rule" : "border-line"}`}
          >
            <span className="shrink-0 font-mono text-xs leading-[2.1] text-muted">
              {String(index + 1).padStart(2, "0")}
            </span>
            <span className="text-[17px] leading-normal font-medium tracking-[-0.01em]">
              {line}
            </span>
          </li>
        ))}
      </ol>
      <Link href={monthlyPath(report)} className="font-medium">
        리포트 전문 읽기 →
      </Link>
    </div>
  );
}
