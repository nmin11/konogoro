/** Every posting page says it is an AI translation and that the original wins. */
export function TranslationNotice({ sourceUrl }: { sourceUrl: string }) {
  return (
    <div className="mx-auto max-w-280 px-6 pt-6">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-[14px] border border-line bg-wash px-6 py-5">
        <div className="flex min-w-0 flex-[999_1_420px] flex-col gap-0.5">
          <strong>일본어 원문을 한국어로 옮겨 정리한 페이지입니다</strong>
          <span className="text-sm text-muted">
            번역에는 AI를 사용했습니다. 지원하기 전에 반드시 원문을 확인해
            주세요. 내용이 다르면 원문이 우선합니다.
          </span>
        </div>
        <a
          href={sourceUrl}
          target="_blank"
          rel="noreferrer"
          className="rounded-full bg-ink px-5 py-3 font-medium text-white no-underline hover:bg-body hover:text-white"
        >
          원문 보기 (기업 채용 페이지) ↗
        </a>
      </div>
    </div>
  );
}
