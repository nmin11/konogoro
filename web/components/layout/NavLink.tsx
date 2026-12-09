"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

/** A menu entry, bold on the pages under it. */
export function NavLink({
  href,
  under,
  children,
}: {
  href: string;
  under: string[];
  children: ReactNode;
}) {
  const pathname = usePathname();
  const current = under.some((prefix) =>
    prefix === "/" ? pathname === "/" : pathname.startsWith(prefix),
  );
  return (
    <Link
      href={href}
      aria-current={current ? "page" : undefined}
      className={`px-3 py-2.5 text-[15px] no-underline ${current ? "font-bold" : ""}`}
    >
      {children}
    </Link>
  );
}
