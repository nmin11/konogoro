import { formatBonus, formatFixedOvertime } from "@/lib/format";
import { RETIREMENT_LABEL } from "@/lib/labels";
import type { JobDetail } from "@/lib/types";
import { DetailSection } from "./DetailSection";
import { SourceQuote } from "./SourceQuote";

interface Line {
  text: string | null;
  sentences: string[];
}

/** A line put together from the stored values names its part; a translated line already does. */
const named = (label: string, value: string | null) => value && `${label}: ${value}`;

/**
 * The parts of the pay, one line each in Korean with the posting's own words under it:
 * fixed overtime pay, bonus, retirement pay, and pay it gives for one person's case.
 * The line is the translation of those words.
 * A posting without one (facts-only, or closed) gets the line put together from its values,
 * and its examples are only said to exist.
 */
export function PayStructure({ job }: { job: JobDetail }) {
  const { extracted: x } = job;
  const ko = job.translation.pay_ko;
  const examples = ko?.examples ?? [];
  const lines: Line[] = [
    {
      text: ko?.fixed_overtime ?? named("고정 잔업비", formatFixedOvertime(x)),
      sentences: x.fixed_overtime_source_text,
    },
    {
      text: ko?.bonus ?? named("상여", formatBonus(x)),
      sentences: x.bonus_source_text,
    },
    {
      text:
        ko?.retirement ??
        named(
          "퇴직금",
          x.retirement_pay === "unknown" ? null : RETIREMENT_LABEL[x.retirement_pay],
        ),
      sentences: x.retirement_source_text,
    },
  ].filter((line) => line.text);
  const paired =
    examples.length > 0 && examples.length === x.pay_example_source_text.length;

  if (lines.length === 0 && !job.has_pay_example) return null;

  return (
    <DetailSection title="급여와 보상">
      <ul className="flex list-disc flex-col gap-2 pl-5">
        {lines.map(({ text, sentences }) => (
          <li key={text}>
            {text}
            <Quote sentences={sentences} />
          </li>
        ))}
        {paired &&
          examples.map((example, index) => (
            <li key={example}>
              {example}
              <Quote sentences={[x.pay_example_source_text[index]]} />
            </li>
          ))}
        {!paired && job.has_pay_example && (
          <li>
            연봉 예시:{" "}
            {examples.length > 0
              ? examples.join(" / ")
              : x.pay_example_source_text.length > 0
                ? "공고에 적힌 사례"
                : "있음 (금액은 원문에서 확인)"}
            <Quote sentences={x.pay_example_source_text} />
          </li>
        )}
      </ul>
    </DetailSection>
  );
}

function Quote({ sentences }: { sentences: string[] }) {
  if (sentences.length === 0) return null;
  return (
    <div className="mt-1.5">
      <SourceQuote sentences={sentences} />
    </div>
  );
}
