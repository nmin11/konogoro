"use client";

import type { MonthlyReport } from "@/lib/types";
import { Note, ReportSection } from "./ReportSection";
import { RoleTabs, StackBars, useRolePick } from "./StackChart";

/** Required technologies of one role at a time; roles without postings have no tab. */
export function StackSection({ report }: { report: MonthlyReport }) {
  const { roles, picked, setPicked, name } = useRolePick(report);
  return (
    <ReportSection
      number={2}
      title="스택"
      lead={`${name} 공고가 필수 요건에 적은 기술의 비율`}
    >
      <RoleTabs roles={roles} picked={picked} onPick={setPicked} />
      <StackBars report={report} role={picked} />
      <Note>{report.text.notes.stack[picked]}</Note>
    </ReportSection>
  );
}
