import type { MonthlyReport } from "@/lib/types";
import {
  formatCount,
  formatShare,
  shortMonth,
  sourceLabel,
} from "@/lib/monthly";
import { DataTable } from "./DataTable";
import { ReportSection } from "./ReportSection";

/** Where the postings come from, largest first, and what the numbers cannot say. */
export function SourcesSection({ report }: { report: MonthlyReport }) {
  const mono = (text: string) => <span className="font-mono">{text}</span>;
  const before = shortMonth(report.previous_month);
  return (
    <ReportSection
      number={7}
      title="수집 기준과 한계"
      lead="이 리포트의 숫자를 읽기 전에 알아둘 점"
    >
      <DataTable
        columns={["출처", "신규 공고", "비중", "열린 공고", "공개 수준"]}
        rows={report.sources.map((source) => ({
          key: source.source,
          cells: [
            source.source === "company_pages"
              ? `${sourceLabel(source.source)} (${source.companies}곳)`
              : sourceLabel(source.source),
            mono(formatCount(source.new)),
            mono(formatShare(source.new, report.new_count)),
            mono(formatCount(source.open)),
            source.facts_only ? "값과 원문 링크만" : "한국어 번역",
          ],
        }))}
      />
      <ul className="flex max-w-[680px] list-disc flex-col gap-2 pl-5">
        {report.previous_partial && (
          <li>
            수집을 시작하기 전에 이미 내려간 {before} 공고는 세지 못했습니다.{" "}
            {before} 숫자는 실제보다 적습니다.
          </li>
        )}
        <li>
          신규 공고는 공고에 적힌 게시일로 셉니다. 게시일이 없으면 수집기가
          처음 본 날로 셉니다.
        </li>
        <li>
          공고 수가 많은 출처가 전체 비율을 좌우합니다. 위의 출처별 건수를
          함께 보세요.
        </li>
        <li>
          요건의 분류와 번역에는 AI를 사용했고, 이 리포트의 글은 AI가 쓴
          초안을 사람이 검수했습니다.
        </li>
        <li>
          표본이 작은 항목은 한두 기업의 채용에 따라 크게 움직일 수 있습니다.
        </li>
      </ul>
    </ReportSection>
  );
}
