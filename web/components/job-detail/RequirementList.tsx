import type { RequirementQuote } from "@/lib/format";
import { withoutOriginal } from "@/lib/format";
import { DetailSection } from "./DetailSection";
import { SourceQuote } from "./SourceQuote";

/**
 * Required or preferred requirements, one line per item of the original.
 * Korean only: the posting's own wording in parentheses is dropped.
 * A quote sits under the first item that names its keyword, else under the list.
 */
export function RequirementList({
  title,
  items,
  quotes = [],
}: {
  title: string;
  items: string[];
  quotes?: RequirementQuote[];
}) {
  const lines = items.map(withoutOriginal);

  const placed = new Map<number, RequirementQuote[]>();
  const unplaced: RequirementQuote[] = [];
  for (const quote of quotes) {
    const index = lines.findIndex((line) => line.includes(quote.keyword));
    if (index === -1) unplaced.push(quote);
    else placed.set(index, [...(placed.get(index) ?? []), quote]);
  }

  return (
    <DetailSection title={title}>
      <div className="flex flex-col gap-2.5">
        <ul className="flex list-disc flex-col gap-2 pl-5">
          {lines.map((text, index) => (
            <li key={items[index]}>
              {text}
              {placed.get(index)?.map((quote) => (
                <div key={quote.keyword} className="mt-1.5">
                  <SourceQuote sentences={quote.sentences} />
                </div>
              ))}
            </li>
          ))}
        </ul>
        {unplaced.map((quote) => (
          <SourceQuote
            key={quote.keyword}
            label={`${quote.keyword} 요건의 원문 표현`}
            sentences={quote.sentences}
          />
        ))}
      </div>
    </DetailSection>
  );
}
