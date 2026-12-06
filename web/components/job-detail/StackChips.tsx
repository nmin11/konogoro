import type { Extracted } from "@/lib/types";

const CHIP_CLASS = "rounded-full px-2.5 py-1";

/** Filled chips are required, outlined ones preferred. */
export function StackChips({
  stack,
}: {
  stack: Pick<Extracted, "stack_required" | "stack_preferred" | "stack_any_of">;
}) {
  const { stack_required, stack_preferred, stack_any_of } = stack;
  if (stack_required.length + stack_preferred.length + stack_any_of.length === 0) {
    return null;
  }

  return (
    <div className="flex flex-col gap-2.5">
      <h2 className="font-bold">기술 스택</h2>
      <div className="flex flex-wrap gap-1.5 font-mono text-[13px]">
        {stack_required.map((name) => (
          <span key={name} className={`${CHIP_CLASS} bg-mint`}>
            {name}
          </span>
        ))}
        {stack_any_of.map((group) => (
          <span key={group.join("|")} className={`${CHIP_CLASS} bg-mint`}>
            {group.join(" 또는 ")}
          </span>
        ))}
        {stack_preferred.map((name) => (
          <span key={name} className={`${CHIP_CLASS} border border-rule`}>
            {name}
          </span>
        ))}
      </div>
      <span className="text-[13px] text-muted">
        색이 채워진 항목은 필수, 테두리만 있는 항목은 우대입니다.
      </span>
    </div>
  );
}
