import Link from "next/link";
import { NavLink } from "./NavLink";

// The canvas also has 새 리포트 알림 in the menu.
// Notifications are on hold; the feed is linked from the footer.
// 리포트 in the menu is the monthly report, which is not built yet.
export function SiteHeader() {
  return (
    <header className="border-b border-rule">
      <div className="mx-auto flex max-w-280 flex-wrap items-center justify-between gap-4 px-6 py-4">
        <Link
          href="/"
          className="font-sans text-[22px] font-bold tracking-[-0.02em] no-underline"
        >
          このごろ
        </Link>
        <nav aria-label="주요 메뉴" className="flex flex-wrap items-center gap-2">
          <NavLink href="/" under={["/", "/weekly/"]}>
            홈
          </NavLink>
          <NavLink href="/jobs/" under={["/jobs/"]}>
            공고
          </NavLink>
        </nav>
      </div>
    </header>
  );
}
