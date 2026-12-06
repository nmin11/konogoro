import Link from "next/link";

// The canvas also has 리포트 and 새 리포트 알림 in the menu.
// They join when those pages exist (W5).
export function SiteHeader() {
  return (
    <header className="border-b border-rule">
      <div className="mx-auto flex max-w-280 flex-wrap items-center justify-between gap-4 px-6 py-4">
        <Link
          href="/jobs/"
          className="font-sans text-[22px] font-bold tracking-[-0.02em] no-underline"
        >
          このごろ
        </Link>
        <nav aria-label="주요 메뉴" className="flex flex-wrap items-center gap-2">
          <Link
            href="/jobs/"
            className="px-3 py-2.5 text-[15px] font-bold no-underline"
          >
            공고
          </Link>
        </nav>
      </div>
    </header>
  );
}
