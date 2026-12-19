import Link from "next/link";
import type { ReactNode } from "react";
import type { MonthlyReport } from "@/lib/types";
import {
  formatCount,
  formatMonth,
  monthlyPath,
  share,
  shortMonth,
  withoutJapanese,
} from "@/lib/monthly";

function KeyNumber({
  label,
  note,
  children,
}: {
  label: string;
  note: string;
  children: ReactNode;
}) {
  return (
    <div className="flex flex-col gap-0.5 border-b border-line py-4.5">
      <div className="text-sm text-muted">{label}</div>
      <div className="flex flex-wrap items-baseline gap-x-2.5">
        <span className="text-[40px] leading-[1.2] font-bold tracking-[-0.02em]">
          {children}
        </span>
        <span className="font-mono text-[13px] text-muted">{note}</span>
      </div>
    </div>
  );
}

/** The newest monthly report at the top of the home: its title, lead and three key numbers. */
export function MonthlyHero({ report }: { report: MonthlyReport }) {
  const before = shortMonth(report.previous_month);
  const noJapanese = withoutJapanese(report);
  const pay = report.salary.all;
  const amount = (value: number | null) =>
    value === null ? "–" : Math.round(value).toLocaleString("ko-KR");
  return (
    <section className="mx-auto flex max-w-280 flex-wrap gap-14 px-6 pt-16 pb-14">
      <div className="flex min-w-0 flex-[999_1_520px] flex-col gap-5">
        <div className="font-mono text-[13px] tracking-[0.04em] text-accent">
          월간 리포트 · {formatMonth(report.month)}호
        </div>
        <h1 className="text-[32px] leading-[1.3] font-bold tracking-[-0.03em] sm:text-[46px]">
          {report.text.title}
        </h1>
        <p className="max-w-155 text-lg leading-[1.75] text-body">
          {report.text.lead}
        </p>
        <div className="mt-2 flex flex-wrap items-center gap-3">
          <Link
            href={monthlyPath(report)}
            className="rounded-full bg-ink px-5 py-3 font-medium text-on-fill no-underline hover:text-on-fill"
          >
            리포트 전문 읽기
          </Link>
          <span className="font-mono text-[13px] text-muted">
            열린 공고 {formatCount(report.open_count)} · 신규 공고{" "}
            {formatCount(report.new_count)}
          </span>
        </div>
      </div>
      <aside
        aria-label="이번 달 핵심 수치"
        className="flex flex-[1_1_280px] flex-col border-t-2 border-ink"
      >
        <KeyNumber
          label="신규 공고"
          note={`${before} ${formatCount(report.previous_new_count)}${report.previous_partial ? " · 일부만 집계" : ""}`}
        >
          {formatCount(report.new_count)}
        </KeyNumber>
        <KeyNumber
          label="일본어 없이 지원 가능"
          note={`열린 공고의 ${share(noJapanese, report.open_count).toFixed(1)}%`}
        >
          {formatCount(noJapanese)}
        </KeyNumber>
        <KeyNumber
          label="신규 공고의 연봉 중앙값"
          note={`연봉을 밝힌 ${formatCount(pay.stated)}`}
        >
          {amount(pay.min_median)}–{amount(pay.max_median)}
          <span className="text-lg font-medium"> 만 엔</span>
        </KeyNumber>
      </aside>
    </section>
  );
}
