import type { ReactNode } from "react";

function Cell({
  label,
  className,
  children,
}: {
  label: string;
  className: string;
  children: ReactNode;
}) {
  return (
    <div className={`flex flex-[1_1_280px] flex-col gap-2 ${className}`}>
      <div className="text-sm text-muted">{label}</div>
      {children}
    </div>
  );
}

type Breakdown = { label: string; count: number }[];

function BreakdownList({ items }: { items: Breakdown }) {
  return (
    <ul className="flex flex-wrap gap-x-4 gap-y-1 text-body">
      {items.map(({ label, count }) => (
        <li key={label} className="whitespace-nowrap">
          {label} <span className="font-mono text-[13px]">{count}</span>
        </li>
      ))}
    </ul>
  );
}

function Figure({ count }: { count: number }) {
  return (
    <div className="text-4xl leading-[1.2] font-bold tracking-[-0.02em]">
      {count.toLocaleString("ko-KR")}건
    </div>
  );
}

/** The three columns of a week: new postings, closed postings, notable changes. */
export function WeeklyNumbers({
  newCount,
  newByRole,
  newByEngagement,
  closedCount,
  notable,
}: {
  newCount: number;
  newByRole: Breakdown;
  newByEngagement: Breakdown;
  closedCount: number;
  notable: ReactNode;
}) {
  return (
    <div className="flex flex-wrap border-t-2 border-ink">
      <Cell label="새로 올라온 공고" className="py-6 pr-6">
        <Figure count={newCount} />
        <BreakdownList items={newByRole} />
        {newByEngagement.length > 0 && (
          <div className="mt-3 flex flex-col gap-2 border-t border-line pt-4">
            <div className="font-mono text-xs text-muted">사업 형태</div>
            <BreakdownList items={newByEngagement} />
          </div>
        )}
      </Cell>
      <Cell label="마감된 공고" className="border-l border-line p-6">
        <Figure count={closedCount} />
        <p className="text-body">
          채용 페이지의 목록에서 내려간 공고 기준입니다.
        </p>
      </Cell>
      <Cell label="눈에 띄는 변화" className="border-l border-line py-6 pl-6">
        {notable}
      </Cell>
    </div>
  );
}
