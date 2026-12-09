import type { WeeklyReport } from "@/lib/types";
import { formatWeek } from "@/lib/report";

export function WeeklyHeader({
  report,
  latest,
}: {
  report: WeeklyReport;
  latest: boolean;
}) {
  return (
    <div className="flex flex-wrap items-baseline justify-between gap-3">
      <h1 className="text-[28px] leading-[1.35] font-bold tracking-[-0.02em]">
        {latest ? "이번 주 소식" : "주간 소식"}
      </h1>
      <span className="font-mono text-[13px] text-muted">
        주간 · {formatWeek(report)}
      </span>
    </div>
  );
}
