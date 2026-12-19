import type { ReactNode } from "react";

type Tone = "accent" | "outline" | "warn";

const TONE_CLASS: Record<Tone, string> = {
  accent: "bg-accent text-on-fill border-accent",
  outline: "border-control text-ink",
  warn: "border-warn text-warn",
};

/** The small status label next to a title: 신규, 재게시, 마감. */
export function Pill({ tone, children }: { tone: Tone; children: ReactNode }) {
  return (
    <span
      className={`rounded-full border px-2 py-px font-mono text-xs whitespace-nowrap ${TONE_CLASS[tone]}`}
    >
      {children}
    </span>
  );
}
