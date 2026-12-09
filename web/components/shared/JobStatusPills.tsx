import type { JobFacts, JobStatus } from "@/lib/types";
import type { RecentChange } from "@/lib/listing";
import { formatMonthDay } from "@/lib/format";
import { Pill } from "./Pill";

const CHANGE_LABEL: Record<RecentChange, string> = {
  reopened: "재게시",
  salary: "연봉 변경",
  japanese: "일본어 요건 변경",
};

/** Status labels a posting can carry, in the list and on its own page. */
export function JobStatusPills({
  status,
  isNew,
  closesAt,
  recent,
}: {
  status: JobStatus;
  isNew: boolean;
  closesAt: JobFacts["closes_at"];
  recent: RecentChange[];
}) {
  if (status === "closed") return <Pill tone="outline">마감</Pill>;

  return (
    <>
      {isNew && <Pill tone="accent">신규</Pill>}
      {recent.map((change) => (
        <Pill key={change} tone="outline">
          {CHANGE_LABEL[change]}
        </Pill>
      ))}
      {closesAt !== "unknown" && (
        <Pill tone="warn">마감 {formatMonthDay(closesAt)}</Pill>
      )}
    </>
  );
}
