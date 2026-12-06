import type { JobDetail } from "@/lib/types";
import { formatDate } from "@/lib/format";

/** What is known of the posting's timeline: posted, first collected, closed. */
export function ChangeHistory({ job }: { job: JobDetail }) {
  const events = [
    job.extracted.posted_at !== "unknown" && {
      date: job.extracted.posted_at,
      text: "처음 게시됨",
    },
    { date: job.first_seen_at, text: "처음 수집됨" },
    job.closed_at && { date: job.closed_at, text: "마감 확인됨" },
  ].filter((event) => !!event);

  return (
    <div className="flex flex-col gap-2">
      <h2 className="font-bold">변경 이력</h2>
      <ul className="flex flex-col gap-1.5 text-sm">
        {events.map(({ date, text }) => (
          <li key={text} className="flex gap-3">
            <span className="font-mono text-[13px] text-muted">
              {formatDate(date)}
            </span>
            <span>{text}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
