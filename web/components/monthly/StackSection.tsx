"use client";

import { useState } from "react";
import type { MonthlyReport, MonthlyRole } from "@/lib/types";
import {
  MONTHLY_ROLES,
  MONTHLY_ROLE_LABEL,
  formatShare,
  share,
  shareDelta,
  shortMonth,
} from "@/lib/monthly";
import { Bar, Bars } from "./Bar";
import { Basis, Note, ReportSection } from "./ReportSection";

/** Required technologies of one role at a time; roles without postings have no tab. */
export function StackSection({ report }: { report: MonthlyReport }) {
  const roles = MONTHLY_ROLES.filter((role) => report.stacks[role].count > 0);
  const [picked, setPicked] = useState<MonthlyRole>(roles[0]);
  const stack = report.stacks[picked];
  const name = MONTHLY_ROLE_LABEL[picked];
  // The technology whose share rose most stands out.
  const rise = (tech: (typeof stack.techs)[number]) =>
    share(tech.count, stack.count) - share(tech.previous, stack.previous_count);
  const riser = stack.techs.reduce<(typeof stack.techs)[number] | null>(
    (top, tech) => (rise(tech) > (top ? rise(top) : 0) ? tech : top),
    null,
  );
  return (
    <ReportSection
      number={2}
      title="스택"
      lead={`${name} 공고가 필수 요건에 적은 기술의 비율`}
    >
      <div role="group" aria-label="직군 선택" className="flex flex-wrap gap-2">
        {roles.map((role) => (
          <button
            key={role}
            type="button"
            aria-pressed={role === picked}
            onClick={() => setPicked(role)}
            className={`min-h-11 cursor-pointer rounded-full border px-4 text-sm ${
              role === picked
                ? "border-ink bg-ink font-medium text-white"
                : "border-control bg-white text-ink"
            }`}
          >
            {MONTHLY_ROLE_LABEL[role]}
          </button>
        ))}
      </div>
      <Bars
        label={`${name} 공고의 필수 기술 비율. ${stack.techs
          .map((tech) => `${tech.name} ${formatShare(tech.count, stack.count)}`)
          .join(", ")}`}
      >
        {stack.techs.map((tech) => (
          <Bar
            key={tech.name}
            mono
            label={tech.name}
            width={share(tech.count, stack.count)}
            value={formatShare(tech.count, stack.count)}
            delta={shareDelta(
              tech.count,
              stack.count,
              tech.previous,
              stack.previous_count,
            )}
            highlight={tech === riser}
          />
        ))}
      </Bars>
      <Basis>
        신규 {name} 공고 {stack.count}건 기준 · 여러 기술 중 하나를 요구하는
        경우도 함께 셈 · 변화는 {shortMonth(report.previous_month)}(
        {stack.previous_count}건) 대비
      </Basis>
      <Note>{report.text.notes.stack[picked]}</Note>
    </ReportSection>
  );
}
