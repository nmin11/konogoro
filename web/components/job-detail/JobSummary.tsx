import type { Translation } from "@/lib/types";
import { DetailSection } from "./DetailSection";

export function JobSummary({
  summary,
}: {
  summary: NonNullable<Translation["summary_ko"]>;
}) {
  return (
    <DetailSection title="업무 내용">
      <p>{summary.text}</p>
      {summary.points.length > 0 && (
        <ul className="flex list-disc flex-col gap-1.5 pl-5">
          {summary.points.map((point) => (
            <li key={point}>{point}</li>
          ))}
        </ul>
      )}
    </DetailSection>
  );
}
