import type { MonthlyReport } from "@/lib/types";
import {
  EXPERIENCE_LABEL,
  MONTHLY_ROLE_LABEL,
  formatManYen,
  formatShare,
  shareDelta,
} from "@/lib/monthly";
import { Bar, Bars } from "./Bar";
import { DataTable } from "./DataTable";
import { Basis, Note, ReportSection } from "./ReportSection";

// Below this many postings a median says little.
const FEW = 5;

/** The least experience new postings ask for, and their pay by role. */
export function PaySection({ report }: { report: MonthlyReport }) {
  const { stated, previous_stated, bands } = report.experience;
  const most = Math.max(...bands.map(({ count }) => count), 1);
  const mono = (text: string) => <span className="font-mono">{text}</span>;
  return (
    <ReportSection
      number={4}
      title="경력과 연봉"
      lead="공고가 요구하는 최소 경력의 분포와 직군별 연봉"
    >
      <Bars
        label={`최소 경력 요건 분포. ${bands
          .map(({ key, count }) => `${EXPERIENCE_LABEL[key]} ${formatShare(count, stated)}`)
          .join(", ")}`}
      >
        {bands.map(({ key, count, previous }) => (
          <Bar
            key={key}
            label={EXPERIENCE_LABEL[key]}
            labelClass="basis-24"
            width={(100 * count) / most}
            value={formatShare(count, stated)}
            delta={shareDelta(count, stated, previous, previous_stated)}
            highlight={count === most}
          />
        ))}
      </Bars>
      <Basis>
        최소 경력을 적은 {stated}건 기준 (신규 공고 {report.new_count}건 중)
      </Basis>
      <DataTable
        columns={["직군", "하한 중앙값", "상한 중앙값", "연봉 공개 비율"]}
        rows={report.salary.roles
          .filter(({ count }) => count > 0)
          .map((role) => ({
            key: role.key,
            cells:
              role.stated < FEW
                ? [
                    MONTHLY_ROLE_LABEL[role.key],
                    "–",
                    "–",
                    mono(`${FEW}건 미만 (${role.stated}/${role.count})`),
                  ]
                : [
                    MONTHLY_ROLE_LABEL[role.key],
                    mono(formatManYen(role.min_median)),
                    mono(formatManYen(role.max_median)),
                    mono(
                      `${formatShare(role.stated, role.count)} (${role.stated}/${role.count})`,
                    ),
                  ],
          }))}
      />
      <Basis>연봉을 밝힌 신규 공고만 집계 · 월급만 적은 공고는 제외</Basis>
      <Note>{report.text.notes.pay}</Note>
    </ReportSection>
  );
}
