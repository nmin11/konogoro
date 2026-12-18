import type { ReadArticle } from "@/lib/types";
import { ArticleLinks } from "@/components/shared/ArticleLinks";

/**
 * What developers in Japan read most in the week, whoever wrote it.
 * Nothing when the week has none.
 */
export function ReadArticles({ articles }: { articles: ReadArticle[] }) {
  if (articles.length === 0) return null;
  return (
    <section className="flex flex-col gap-4">
      <div className="flex flex-col gap-1.5">
        <h2 className="text-xl leading-[1.4] font-bold tracking-[-0.02em]">
          많이 읽힌 글
        </h2>
        <p className="text-[15px] text-muted">
          이 주에 일본 개발자들이 가장 많이 북마크한 글입니다. 제목을 누르면
          원문으로 이동합니다.
        </p>
      </div>
      <ArticleLinks articles={articles} />
    </section>
  );
}
