import type { Extracted } from "@/lib/types";
import { BENEFIT_LABEL, LEADING_BENEFITS } from "@/lib/labels";

/** Benefit tags. Relocation and language support lead, and are filled. */
export function BenefitChips({ benefits }: { benefits: Extracted["benefits"] }) {
  if (benefits.length === 0) return null;

  const leading = LEADING_BENEFITS.filter((tag) => benefits.includes(tag));
  const rest = benefits.filter((tag) => !LEADING_BENEFITS.includes(tag));

  return (
    <div className="flex flex-col gap-2.5">
      <h2 className="font-bold">복리후생</h2>
      <div className="flex flex-wrap gap-1.5 text-[13px]">
        {leading.map((tag) => (
          <span key={tag} className="rounded-full bg-mint px-2.5 py-1">
            {BENEFIT_LABEL[tag]}
          </span>
        ))}
        {rest.map((tag) => (
          <span key={tag} className="rounded-full border border-rule px-2.5 py-1">
            {BENEFIT_LABEL[tag]}
          </span>
        ))}
      </div>
    </div>
  );
}
