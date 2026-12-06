import type { RequirementQuote } from "@/lib/format";
import { splitOriginal } from "@/lib/format";
import { DetailSection } from "./DetailSection";
import { SourceQuote } from "./SourceQuote";

/**
 * Required or preferred requirements, one line per item of the original.
 * The posting's own wording in parentheses stays hidden until asked for.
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
  const lines = items.map(splitOriginal);
  const hasOriginals = lines.some((line) => line.original);

  const placed = new Map<number, RequirementQuote[]>();
  const unplaced: RequirementQuote[] = [];
  for (const quote of quotes) {
    const index = lines.findIndex((line) => line.text.includes(quote.keyword));
    if (index === -1) unplaced.push(quote);
    else placed.set(index, [...(placed.get(index) ?? []), quote]);
  }

  return (
    <DetailSection title={title}>
      <div className="group flex flex-col gap-2.5">
        {hasOriginals && (
          <label className="flex min-h-11 items-center gap-2 self-start text-sm text-muted">
            <input type="checkbox" className="size-4.5 accent-accent" />
            원문 표현 함께 보기
          </label>
        )}
        <ul className="flex list-disc flex-col gap-2 pl-5">
          {lines.map(({ text, original }, index) => (
            <li key={items[index]}>
              {text}
              {original && (
                <span lang="ja" className="hidden text-muted group-has-checked:inline">
                  {" "}
                  ({original})
                </span>
              )}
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
