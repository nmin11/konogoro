const BUTTON_CLASS =
  "rounded-full border border-control px-[18px] py-[11px] font-medium no-underline";

/** Links, so a page opens in a new tab too; a plain click turns the page in place. */
export function Pagination({
  page,
  pages,
  hrefOf,
  onTurn,
}: {
  page: number;
  pages: number;
  hrefOf: (page: number) => string;
  onTurn: (page: number) => void;
}) {
  if (pages <= 1) return null;

  const link = (to: number, text: string) => (
    <a
      href={hrefOf(to)}
      onClick={(event) => {
        if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        onTurn(to);
      }}
      className={BUTTON_CLASS}
    >
      {text}
    </a>
  );

  return (
    <nav
      aria-label="페이지"
      className="flex flex-wrap items-center justify-between gap-3 pt-5"
    >
      <span className="font-mono text-[13px] text-muted">
        {page} / {pages} 페이지
      </span>
      <div className="flex gap-2">
        {page > 1 && link(page - 1, "← 이전 페이지")}
        {page < pages && link(page + 1, "다음 페이지 →")}
      </div>
    </nav>
  );
}
