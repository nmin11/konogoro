import Link from "next/link";
import { pageHref } from "@/lib/listing";

const BUTTON_CLASS =
  "rounded-full border border-control px-[18px] py-[11px] font-medium no-underline";

export function Pagination({ page, pages }: { page: number; pages: number }) {
  if (pages <= 1) return null;

  return (
    <nav
      aria-label="페이지"
      className="flex flex-wrap items-center justify-between gap-3 pt-5"
    >
      <span className="font-mono text-[13px] text-muted">
        {page} / {pages} 페이지
      </span>
      <div className="flex gap-2">
        {page > 1 && (
          <Link href={pageHref(page - 1)} className={BUTTON_CLASS}>
            ← 이전 페이지
          </Link>
        )}
        {page < pages && (
          <Link href={pageHref(page + 1)} className={BUTTON_CLASS}>
            다음 페이지 →
          </Link>
        )}
      </div>
    </nav>
  );
}
