import type { Extracted } from "@/lib/types";

const CHIP_CLASS = "rounded-full px-2.5 py-1";

const ROW_CLASS = "flex flex-wrap items-center gap-1.5";

/**
 * Filled chips are required, outlined ones preferred.
 * A group of which one is enough gets a row of its own with dashed chips,
 * so a long group wraps like any other row.
 */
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
      <div className="flex flex-col gap-2.5 font-mono text-[13px]">
        {stack_required.length > 0 && (
          <div className={ROW_CLASS}>
            {stack_required.map((name) => (
              <span key={name} className={`${CHIP_CLASS} bg-mint`}>
                {name}
              </span>
            ))}
          </div>
        )}
        {stack_any_of.map((group) => (
          <div key={group.join("|")} className="flex flex-col gap-1.5">
            <span className="font-sans text-[13px] text-muted">다음 중 하나</span>
            <div className={ROW_CLASS}>
              {group.map((name) => (
                <span
                  key={name}
                  className={`${CHIP_CLASS} border border-dashed border-control bg-mint`}
                >
                  {name}
                </span>
              ))}
            </div>
          </div>
        ))}
        {stack_preferred.length > 0 && (
          <div className={ROW_CLASS}>
            {stack_preferred.map((name) => (
              <span key={name} className={`${CHIP_CLASS} border border-rule`}>
                {name}
              </span>
            ))}
          </div>
        )}
      </div>
      <span className="text-[13px] text-muted">
        색이 채워진 항목은 필수, 점선 테두리는 그중 하나만 필수, 테두리만 있는
        항목은 우대입니다.
      </span>
    </div>
  );
}
