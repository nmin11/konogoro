import type { JobSource } from "@/lib/types";

const LANGUAGE_LABEL = { ja: "일본어", en: "영어" } as const;

/** One link per edition; a posting up in two languages names each. */
export function SourceLink({ sources }: { sources: JobSource[] }) {
  return (
    <>
      {sources.map((source) => (
        <a
          key={source.url}
          href={source.url}
          target="_blank"
          rel="noreferrer"
          className="rounded-full border border-control px-5 py-3 text-center font-medium no-underline"
        >
          {sources.length > 1
            ? `${LANGUAGE_LABEL[source.language]} 원문 보기 ↗`
            : "원문 보기 ↗"}
        </a>
      ))}
    </>
  );
}
