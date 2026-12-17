import type { Delta } from "@/lib/monthly";

/** One row of a bar chart: a name, a bar, a value and its change from the month before. */
export function Bar({
  label,
  width,
  value,
  delta,
  note,
  highlight = false,
  mono = false,
  animate = false,
  labelClass = "basis-[132px]",
}: {
  label: string;
  /** 0 to 100. */
  width: number;
  value: string;
  delta?: Delta | null;
  /** Shown in place of a change, like the count of the month before. */
  note?: string;
  highlight?: boolean;
  mono?: boolean;
  animate?: boolean;
  labelClass?: string;
}) {
  const deltaTone =
    delta?.direction === "down"
      ? "text-warn"
      : highlight
        ? "text-accent"
        : "text-muted";
  return (
    <div className="flex items-center gap-3">
      <span
        className={`shrink-0 grow-0 text-sm ${labelClass} ${mono ? "font-mono" : ""} ${highlight ? "font-medium text-accent" : ""}`}
      >
        {label}
      </span>
      <div className="h-5.5 flex-auto overflow-hidden rounded-md bg-[#dcede5]">
        <div
          className={`h-5.5 rounded-md ${highlight ? "bg-accent" : "bg-[#9ccdb8]"} ${animate
            ? "transition-[width,background-color] duration-500 ease-out motion-reduce:transition-none starting:w-0!"
            : ""
            }`}
          style={{ width: `${Math.max(0, Math.min(100, width))}%` }}
        />
      </div>
      <span className="shrink-0 grow-0 basis-14 text-right font-mono text-sm">
        {value}
      </span>
      <span
        className={`shrink-0 grow-0 basis-24 text-right font-mono text-[13px] ${delta ? deltaTone : "text-muted"}`}
      >
        {delta?.text ?? note ?? ""}
      </span>
    </div>
  );
}

export function Bars({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div role="img" aria-label={label} className="flex flex-col gap-3">
      {children}
    </div>
  );
}
