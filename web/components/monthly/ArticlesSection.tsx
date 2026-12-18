import type { MonthlyReport } from "@/lib/types";
import { ArticleLinks } from "@/components/shared/ArticleLinks";
import { Basis, ReportSection } from "./ReportSection";

/** What the industry was reading while these postings went up. */
export function ArticlesSection({ report }: { report: MonthlyReport }) {
  const articles = report.articles ?? [];
  return (
    <ReportSection
      number={7}
      title="많이 읽힌 글"
      lead="이달에 일본 개발자들이 많이 북마크한 글 가운데 고른 것"
    >
      {articles.length > 0 ? (
        <ArticleLinks articles={articles} />
      ) : (
        <p className="max-w-170">이달에는 고른 글이 없습니다.</p>
      )}
      <Basis>
        출처: 하테나 북마크의 개발 분야 인기 글 · 북마크가 많은 순으로 후보를
        뽑아 운영자가 골랐습니다 · 제목을 누르면 원문으로 이동합니다
      </Basis>
    </ReportSection>
  );
}
