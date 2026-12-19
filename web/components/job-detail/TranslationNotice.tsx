import type { Disclosure } from "@/lib/types";

const COPY = {
  full: {
    heading: "일본어 원문을 한국어로 옮겨 정리한 페이지입니다",
    body: "번역에는 AI를 사용했습니다. 지원하기 전에 반드시 원문을 확인해 주세요. 내용이 다르면 원문이 우선합니다.",
    link: "원문 보기 (기업 채용 페이지) ↗",
  },
  facts: {
    heading: "이 공고는 번역을 제공하지 않습니다",
    body: "공고가 실린 사이트의 이용 약관에 따라, 기술 스택·연봉·언어 요건처럼 공고에서 읽은 항목만 정리했습니다. 항목은 AI가 읽은 것이니 업무 내용과 지원 조건은 원문에서 확인해 주세요.",
    link: "원문 보기 ↗",
  },
} as const;

/** Every posting page says how it was made and that the original wins. */
export function TranslationNotice({
  sourceUrl,
  disclosure,
}: {
  sourceUrl: string;
  disclosure: Disclosure;
}) {
  const copy = COPY[disclosure] ?? COPY.full;
  return (
    <div className="mx-auto max-w-280 px-6 pt-6">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-[14px] border border-line bg-wash px-6 py-5">
        <div className="flex min-w-0 flex-[999_1_420px] flex-col gap-0.5">
          <strong>{copy.heading}</strong>
          <span className="text-sm text-muted">{copy.body}</span>
        </div>
        <a
          href={sourceUrl}
          target="_blank"
          rel="noreferrer"
          className="rounded-full bg-ink px-5 py-3 font-medium text-on-fill no-underline hover:bg-body hover:text-on-fill"
        >
          {copy.link}
        </a>
      </div>
    </div>
  );
}
