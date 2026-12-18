/** The sections of the report, in order; a section's number is its place here. */
export const SECTIONS = [
  "공고 규모",
  "스택",
  "언어",
  "경력과 연봉",
  "사업 형태",
  "채용이 활발한 기업",
  "많이 읽힌 글",
  "수집 기준과 한계",
] as const;

export function Contents() {
  return (
    <nav
      aria-label="목차"
      className="flex flex-[1_1_200px] flex-col gap-1 lg:sticky lg:top-6"
    >
      <strong className="border-b-2 border-ink pb-2 text-sm">목차</strong>
      <ol>
        {SECTIONS.map((title, index) => (
          <li key={title}>
            <a
              href={`#s${index + 1}`}
              className="flex gap-2.5 border-b border-line py-2.5 no-underline"
            >
              <span className="font-mono text-[13px] text-muted">
                {String(index + 1).padStart(2, "0")}
              </span>
              <span className="text-[15px]">{title}</span>
            </a>
          </li>
        ))}
      </ol>
    </nav>
  );
}
