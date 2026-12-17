import type { MonthlyReport } from "@/lib/types";
import {
  MONTHLY_ROLE_LABEL,
  formatCount,
  shortMonth,
} from "@/lib/monthly";
import { Bar, Bars } from "./Bar";
import { Basis, Note, ReportSection } from "./ReportSection";

/** New postings by role, next to the count of the month before. */
export function ScaleSection({ report }: { report: MonthlyReport }) {
  const most = Math.max(...report.roles.map(({ count }) => count), 1);
  // The largest of the named roles; "other" gathers many and is not one of them.
  const lead = report.roles
    .filter(({ key }) => key !== "other")
    .reduce((top, role) => (role.count > top.count ? role : top));
  const before = shortMonth(report.previous_month);
  return (
    <ReportSection number={1} title="공고 규모" lead="직군별 신규 공고 수">
      <Bars
        label={`직군별 신규 공고 수. ${report.roles
          .map(({ key, count }) => `${MONTHLY_ROLE_LABEL[key]} ${count}건`)
          .join(", ")}`}
      >
        {report.roles.map(({ key, count, previous }) => (
          <Bar
            key={key}
            label={MONTHLY_ROLE_LABEL[key]}
            labelClass="basis-[110px]"
            width={(100 * count) / most}
            value={formatCount(count)}
            note={`${before} ${formatCount(previous)}`}
            highlight={key === lead.key && count > 0}
          />
        ))}
      </Bars>
      <Basis>
        신규 공고 {formatCount(report.new_count)} · {before}{" "}
        {formatCount(report.previous_new_count)}
        {report.previous_partial && ` · ${before}은 일부만 집계`}
      </Basis>
      <Note>{report.text.notes.scale}</Note>
    </ReportSection>
  );
}
