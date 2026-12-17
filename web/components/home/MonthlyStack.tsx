"use client";

import type { MonthlyReport } from "@/lib/types";
import { RoleTabs, StackBars, useRolePick } from "@/components/monthly/StackChart";

/** The stack chart of the monthly report, on the home. */
export function MonthlyStack({ report }: { report: MonthlyReport }) {
  const { roles, picked, setPicked, name } = useRolePick(report);
  return (
    <div className="flex min-w-0 flex-[999_1_520px] flex-col gap-5">
      <div className="flex flex-col gap-1.5">
        <h2 className="text-[28px] leading-[1.35] font-bold tracking-[-0.02em]">
          {name} 공고의 필수 스택
        </h2>
        <p className="text-muted">
          필수 요건에 해당 기술을 적은 공고의 비율과 전월 대비 변화
        </p>
      </div>
      <RoleTabs roles={roles} picked={picked} onPick={setPicked} />
      <StackBars report={report} role={picked} />
    </div>
  );
}
