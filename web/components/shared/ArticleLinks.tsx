import type { ReadArticle } from "@/lib/types";

/**
 * Widely read articles as a list of links.
 * A title is shown in Korean over the original once it has been translated.
 */
export function ArticleLinks({ articles }: { articles: ReadArticle[] }) {
  return (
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
  );
}
