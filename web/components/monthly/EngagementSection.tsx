import type { MonthlyReport } from "@/lib/types";
import {
  MONTHLY_ENGAGEMENT_LABEL,
  formatShare,
  shareDelta,
  shortMonth,
} from "@/lib/monthly";
import { Bar, Bars } from "./Bar";
import { Basis, Note, ReportSection } from "./ReportSection";

/** Whose work the new postings do: the company's own, a client's, or at a client's site. */
export function EngagementSection({ report }: { report: MonthlyReport }) {
  const most = Math.max(...report.engagement.map(({ count }) => count), 1);
  return (
    <ReportSection
      number={5}
      title="사업 형태"
      lead="자사 서비스인지, 수탁이나 고객사 상주인지"
    >
      <Bars
        label={`사업 형태별 신규 공고 비율. ${report.engagement
          .map(
            ({ key, count }) =>
              `${MONTHLY_ENGAGEMENT_LABEL[key]} ${formatShare(count, report.new_count)}`,
          )
          .join(", ")}`}
      >
        {report.engagement.map(({ key, count, previous }) => (
          <Bar
            key={key}
            label={MONTHLY_ENGAGEMENT_LABEL[key]}
            labelClass="basis-[190px]"
            width={(100 * count) / most}
            value={formatShare(count, report.new_count)}
            delta={shareDelta(
              count,
              report.new_count,
              previous,
              report.previous_new_count,
            )}
            highlight={key === "in_house"}
          />
        ))}
      </Bars>
      <Basis>
        신규 공고 {report.new_count}건 기준 · 변화는{" "}
        {shortMonth(report.previous_month)} 대비
      </Basis>
      <Note>{report.text.notes.engagement}</Note>
    </ReportSection>
  );
}
