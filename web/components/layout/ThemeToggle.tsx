"use client";

import { THEME_KEY } from "@/lib/theme";

/**
 * Switches between the light and the dark theme and remembers the choice.
 * It shows the theme a press leads to: a moon on the light page, a sun on the dark one.
 * Both are rendered and the theme hides one,
 * so the page does not depend on what the server guessed.
 */
export function ThemeToggle() {
  function toggle() {
    const root = document.documentElement;
    const next = root.dataset.theme === "dark" ? "light" : "dark";
    root.dataset.theme = next;
    try {
      localStorage.setItem(THEME_KEY, next);
    } catch {
      // Storage is off: the choice lasts for this page only.
    }
  }
  const icon = {
    width: 20,
    height: 20,
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 1.8,
    strokeLinecap: "round",
    strokeLinejoin: "round",
    "aria-hidden": true,
  } as const;
  return (
    <button
      type="button"
      onClick={toggle}
      className="flex size-10 cursor-pointer items-center justify-center rounded-full text-ink hover:bg-wash"
    >
      <span className="dark:hidden">
        <svg {...icon}>
          <path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5Z" />
        </svg>
        <span className="sr-only">어두운 화면으로 바꾸기</span>
      </span>
      <span className="hidden dark:inline">
        <svg {...icon}>
          <circle cx="12" cy="12" r="4" />
          <path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4" />
        </svg>
        <span className="sr-only">밝은 화면으로 바꾸기</span>
      </span>
    </button>
  );
}
