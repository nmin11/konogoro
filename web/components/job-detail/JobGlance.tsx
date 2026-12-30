import type { ReactNode } from "react";
import type { JobDetail, Unknown } from "@/lib/types";
import {
  EMPLOYMENT_LABEL,
  ENGLISH_LABEL,
  LEVEL_LABEL,
  NOT_STATED,
  OVERSEAS_LABEL,
  RETIREMENT_LABEL,
  ROLE_LABEL,
  SCREENING_LABEL,
  VISA_LABEL,
} from "@/lib/labels";
import {
  formatAmountRange,
  formatBonus,
  formatFixedOvertime,
  formatEngagement,
  formatDate,
  formatLocation,
  formatRemote,
  japaneseLevelText,
  unstatedJapaneseText,
} from "@/lib/format";

interface Fact {
  label: string;
  /** null when the posting does not state it. */
  value: ReactNode | null;
  /** Shown under the value, e.g. that the preferred requirements mention it. */
  note?: string | false;
  mono?: boolean;
  /** Left out entirely when the posting does not state it. */
  optional?: boolean;
}

const known = <T,>(value: T | Unknown): T | null =>
  value === "unknown" ? null : value;

const withGrade = (text: string, grade: string | number | null) =>
  grade === null ? text : `${text} (${grade})`;

function factsOf({ extracted: x, company, language }: JobDetail): Fact[] {
  const toeic = (score: number | Unknown) =>
    score === "unknown" ? null : `TOEIC ${score}`;
  const work = [formatLocation(x), formatRemote(x, company)].filter(Boolean);

  return [
    { label: "직군", value: ROLE_LABEL[x.role] },
    {
      label: "직급",
      value: x.level && x.level !== "unknown" ? LEVEL_LABEL[x.level] : null,
      optional: true,
    },
    {
      label: "경력",
      value:
        x.experience_years_min === "unknown"
          ? null
          : x.experience_years_min === 0
            ? "불문"
            : `${x.experience_years_min}년 이상`,
    },
    {
      label: "일본어",
      value: japaneseLevelText(x) ?? unstatedJapaneseText(language),
      note:
        x.japanese_preferred === "yes" &&
        withGrade("우대 요건에 있음", known(x.jlpt_preferred)),
    },
    {
      label: "영어",
      value:
        x.english_level === "unknown"
          ? null
          : withGrade(ENGLISH_LABEL[x.english_level], toeic(x.toeic_min)),
      note:
        x.english_preferred === "yes" &&
        withGrade("우대 요건에 있음", toeic(x.toeic_preferred)),
      optional: x.english_preferred === "no",
    },
    {
      label: "해외 지원",
      value: known(x.overseas_application) && OVERSEAS_LABEL[x.overseas_application],
    },
    {
      label: "비자 지원",
      value: known(x.visa_support) && VISA_LABEL[x.visa_support],
    },
    {
      label: "연봉",
      value: formatAmountRange(x.salary_min, x.salary_max),
      mono: true,
    },
    {
      label: "월급",
      value: formatAmountRange(x.salary_monthly_min, x.salary_monthly_max),
      mono: true,
      optional: true,
    },
    { label: "고정 잔업비", value: formatFixedOvertime(x), optional: true },
    { label: "상여", value: formatBonus(x), optional: true },
    {
      label: "퇴직금",
      value: known(x.retirement_pay) && RETIREMENT_LABEL[x.retirement_pay],
      optional: true,
    },
    { label: "근무", value: work.length > 0 ? work.join(" · ") : null },
    { label: "고용 형태", value: EMPLOYMENT_LABEL[x.employment_type] },
    { label: "사업 형태", value: formatEngagement(x) },
    {
      label: "코딩 테스트",
      value: known(x.coding_test) && SCREENING_LABEL[x.coding_test],
      optional: true,
    },
    {
      label: "과제",
      value: known(x.tech_assignment) && SCREENING_LABEL[x.tech_assignment],
      optional: true,
    },
    {
      label: "적성 검사",
      value: known(x.aptitude_test) && SCREENING_LABEL[x.aptitude_test],
      optional: true,
    },
    {
      label: "지원 마감",
      value: x.closes_at === "unknown" ? null : formatDate(x.closes_at),
      mono: true,
      optional: true,
    },
  ];
}

/** 한눈에 보기: the stated facts of a posting, one per row. */
export function JobGlance({ job }: { job: JobDetail }) {
  const facts = factsOf(job).filter((fact) => fact.value || !fact.optional);

  return (
    <div className="flex flex-col gap-1 rounded-[14px] border border-line p-5">
      <h2 className="mb-2 font-bold">한눈에 보기</h2>
      <dl className="flex flex-col">
        {facts.map(({ label, value, note, mono }) => (
          <div
            key={label}
            className="flex justify-between gap-4 border-t border-line py-2.5"
          >
            <dt className="shrink-0 text-sm text-muted">{label}</dt>
            <dd className="text-right text-[15px]">
              {value ? (
                <span className={mono ? "font-mono text-sm" : undefined}>
                  {value}
                </span>
              ) : (
                <span className="text-muted">{NOT_STATED}</span>
              )}
              {note && <span className="block text-[13px] text-muted">{note}</span>}
            </dd>
          </div>
        ))}
      </dl>
    </div>
  );
}
