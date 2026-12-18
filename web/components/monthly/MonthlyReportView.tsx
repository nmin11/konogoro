import Link from "next/link";
import type { MonthlyReport } from "@/lib/types";
import { monthlyPath } from "@/lib/monthly";
import { ArticlesSection } from "./ArticlesSection";
import { CompaniesSection } from "./CompaniesSection";
import { Contents } from "./Contents";
import { EngagementSection } from "./EngagementSection";
import { LanguageSection } from "./LanguageSection";
import { MonthlyHeader } from "./MonthlyHeader";
import { PaySection } from "./PaySection";
import { ScaleSection } from "./ScaleSection";
import { SourcesSection } from "./SourcesSection";
import { StackSection } from "./StackSection";

/** One monthly report in full. previous is the issue before it, when there is one. */
export function MonthlyReportView({
  report,
  previous,
}: {
  report: MonthlyReport;
  previous?: MonthlyReport;
}) {
  return (
    <>
      <MonthlyHeader report={report} />
      <div className="mx-auto flex max-w-280 flex-wrap items-start gap-14 px-6 pt-12 pb-18">
        <Contents />
        <article className="flex min-w-0 flex-[999_1_600px] flex-col gap-14">
          <ScaleSection report={report} />
          <StackSection report={report} />
          <LanguageSection report={report} />
          <PaySection report={report} />
          <EngagementSection report={report} />
          <CompaniesSection report={report} />
          <ArticlesSection report={report} />
          <SourcesSection report={report} />
          <div className="flex flex-wrap justify-between gap-3 border-t border-line pt-5">
            {previous ? (
              <Link href={monthlyPath(previous)} className="py-2.5 font-medium">
                ← 지난 호 보기
              </Link>
            ) : (
              <span />
            )}
            <Link href="/jobs/" className="py-2.5 font-medium">
              공고 전체 보기 →
            </Link>
          </div>
        </article>
      </div>
    </>
  );
}
