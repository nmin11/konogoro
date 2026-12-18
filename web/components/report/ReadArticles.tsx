import type { WeeklyArticle } from "@/lib/types";

/**
 * What developers in Japan read most in the week, whoever wrote it.
 * A title is shown in Korean over the original once it has been translated,
 * and leads to the article. Nothing when the week has none.
 */
export function ReadArticles({ articles }: { articles: WeeklyArticle[] }) {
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
      <ol className="flex flex-col border-t border-rule">
        {articles.map((article) => (
          <li key={article.url} className="border-b border-line">
            <a
              href={article.url}
              target="_blank"
              rel="noreferrer"
              className="flex flex-col gap-1 py-4 no-underline"
            >
              <span className="font-mono text-xs text-muted">
                {article.site} ↗
              </span>
              <span
                lang={article.title_ko ? undefined : "ja"}
                className="text-[17px] leading-normal font-medium tracking-[-0.01em]"
              >
                {article.title_ko ?? article.title}
              </span>
              {article.title_ko && (
                <span lang="ja" className="text-[13px] text-muted">
                  {article.title}
                </span>
              )}
            </a>
          </li>
        ))}
      </ol>
    </section>
  );
}
