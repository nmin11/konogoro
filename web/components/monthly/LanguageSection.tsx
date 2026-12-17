import type { MonthlyReport } from "@/lib/types";
import { LANGUAGE_NEED, formatCount, share } from "@/lib/monthly";
import { Basis, Note, ReportSection } from "./ReportSection";

function Stated({
  label,
  count,
  of,
  ofLabel,
}: {
  label: string;
  count: number;
  of: number;
  ofLabel: string;
}) {
  return (
    <div className="flex flex-[1_1_200px] flex-col gap-0.5 rounded-[14px] border border-line px-5 py-4">
      <span className="text-sm text-muted">{label}</span>
      <strong className="text-3xl leading-[1.2] tracking-[-0.02em]">
        {formatCount(count)}
      </strong>
      <span className="font-mono text-xs text-muted">
        {ofLabel} {formatCount(of)} 중
      </span>
    </div>
  );
}

/** What a reader must speak to apply, over every posting open when the month ended. */
export function LanguageSection({ report }: { report: MonthlyReport }) {
  const { needs } = report.language;
  const total = report.open_count;
  return (
    <ReportSection
      number={3}
      title="언어"
      lead="지원하려면 어떤 언어가 필요한가"
    >
      <div className="flex flex-col gap-2.5">
        <div className="flex items-baseline justify-between text-[15px]">
          <strong>열린 공고 전체</strong>
          <span className="font-mono text-[13px] text-muted">
            {formatCount(total)}
          </span>
        </div>
        <div
          role="img"
          aria-label={`필요한 언어별 공고 수. ${needs
            .map(({ key, count }) => `${LANGUAGE_NEED[key].label} ${count}건`)
            .join(", ")}`}
          className="flex h-10 gap-0.5 overflow-hidden rounded-lg"
        >
          {needs
            .filter(({ count }) => count > 0)
            .map(({ key, count }) => (
              <div
                key={key}
                className="flex min-w-[3px] items-center justify-center font-mono text-[13px]"
                style={{
                  flex: `${count} 1 0`,
                  background: LANGUAGE_NEED[key].fill,
                  color: LANGUAGE_NEED[key].onFill,
                }}
              >
                {share(count, total) >= 4 && `${Math.round(share(count, total))}%`}
              </div>
            ))}
        </div>
        <ul className="flex flex-wrap gap-x-5 gap-y-1.5 text-sm">
          {needs.map(({ key, count }) => (
            <li key={key} className="flex items-center gap-1.5">
              <span
                aria-hidden
                className="inline-block size-3 rounded-[3px] border border-rule"
                style={{ background: LANGUAGE_NEED[key].fill }}
              />
              {LANGUAGE_NEED[key].label}
              <span className="font-mono text-[13px]">{formatCount(count)}</span>
            </li>
          ))}
        </ul>
      </div>
      <div className="flex flex-wrap gap-3">
        <Stated
          label="영어 비즈니스 수준을 요구"
          count={report.language.english_business}
          of={report.language.english_stated}
          ofLabel="영어 요건을 적은"
        />
        <Stated
          label="해외 거주자 지원 가능"
          count={report.language.overseas_yes}
          of={report.language.overseas_stated}
          ofLabel="가능 여부를 밝힌"
        />
        <Stated
          label="비자 지원을 명시"
          count={report.language.visa_yes}
          of={report.language.visa_stated}
          ofLabel="비자를 언급한"
        />
      </div>
      <Basis>이달의 신규 공고가 아니라 월말에 열려 있던 공고 전체 기준</Basis>
      <Note>{report.text.notes.language}</Note>
    </ReportSection>
  );
}
