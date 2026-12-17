import type { MonthlyReport } from "@/lib/types";
import { companyName } from "@/lib/format";
import { ROLE_LABEL } from "@/lib/labels";
import { MONTHLY_ENGAGEMENT_LABEL, formatCount } from "@/lib/monthly";
import { DataTable } from "./DataTable";
import { ReportSection } from "./ReportSection";

/** The companies that put up the most postings in the month. */
export function CompaniesSection({ report }: { report: MonthlyReport }) {
  return (
    <ReportSection
      number={6}
      title="채용이 활발한 기업"
      lead="이번 달 신규 공고가 많았던 기업"
    >
      <DataTable
        columns={["기업", "신규 공고", "주요 직군", "사업 형태"]}
        rows={report.companies.map((company) => ({
          key: company.company,
          cells: [
            <span key="name" lang="ja">
              {companyName(company.company)}
            </span>,
            <span key="count" className="font-mono">
              {formatCount(company.count)}
            </span>,
            company.roles.map((role) => ROLE_LABEL[role]).join(" · "),
            MONTHLY_ENGAGEMENT_LABEL[company.engagement],
          ],
        }))}
      />
    </ReportSection>
  );
}
