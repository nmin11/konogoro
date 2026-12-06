import type { JobFacts, JobStatus } from "@/lib/types";
import { formatMonthDay } from "@/lib/format";
import { Pill } from "./Pill";

/** Status labels a posting can carry, in the list and on its own page. */
export function JobStatusPills({
  status,
  isNew,
  closesAt,
}: {
  status: JobStatus;
  isNew: boolean;
  closesAt: JobFacts["closes_at"];
}) {
  if (status === "closed") return <Pill tone="outline">마감</Pill>;

  return (
    <>
      {isNew && <Pill tone="accent">신규</Pill>}
      {closesAt !== "unknown" && (
        <Pill tone="warn">마감 {formatMonthDay(closesAt)}</Pill>
      )}
    </>
  );
}
