import type { ReactNode } from "react";

/** A numbered section of the monthly report. */
export function ReportSection({
  number,
  title,
  lead,
  children,
}: {
  number: number;
  title: string;
  lead: string;
  children: ReactNode;
}) {
  return (
    <section
      id={`s${number}`}
      className="flex scroll-mt-6 flex-col gap-[18px] border-t-2 border-ink pt-6"
    >
      <div className="flex flex-col gap-1">
        <span className="font-mono text-[13px] text-accent">
          {String(number).padStart(2, "0")}
        </span>
        <h2 className="text-[26px] leading-[1.35] font-bold tracking-[-0.02em]">
          {title}
        </h2>
        <p className="text-[15px] text-muted">{lead}</p>
      </div>
      {children}
    </section>
  );
}

/** The written note of a section. Nothing when the month has none. */
export function Note({ children }: { children: string }) {
  return children.trim() ? <p className="max-w-[680px]">{children}</p> : null;
}

/** What a chart counts, in small print under it. */
export function Basis({ children }: { children: ReactNode }) {
  return <p className="font-mono text-xs text-muted">{children}</p>;
}
