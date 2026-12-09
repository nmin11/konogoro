import type { ChangeEvent, JobDetail } from "@/lib/types";
import { formatDate, formatPay, japaneseLevelText } from "@/lib/format";

function changeText(change: ChangeEvent): string {
  if (change.kind === "salary") {
    const pay = (fields: typeof change.before) => formatPay(fields) ?? "비공개";
    return `연봉 ${pay(change.before)} → ${pay(change.after)}`;
  }
  const level = (fields: typeof change.before) =>
    japaneseLevelText({ ...fields, language_either: "no" }) ?? "미기재";
  return `일본어 요건 ${level(change.before)} → ${level(change.after)}`;
}

/**
 * The posting's timeline: posted, first collected, closed and back again,
 * and what changed in its pay and Japanese requirement.
 */
export function ChangeHistory({ job }: { job: JobDetail }) {
  const events = [
    job.extracted.posted_at !== "unknown" && {
      date: job.extracted.posted_at,
      text: "처음 게시됨",
    },
    { date: job.first_seen_at, text: "처음 수집됨" },
    ...job.reopenings.flatMap(({ closed_at, reopened_at }) => [
      { date: closed_at, text: "마감 확인됨" },
      { date: reopened_at, text: "다시 게시됨" },
    ]),
    ...job.changes.map((change) => ({
      date: change.date,
      text: changeText(change),
    })),
    job.closed_at && { date: job.closed_at, text: "마감 확인됨" },
  ]
    .filter((event) => !!event)
    // Stable, so events of one day keep the order above.
    .sort((a, b) => a.date.localeCompare(b.date));

  return (
    <div className="flex flex-col gap-2">
      <h2 className="font-bold">변경 이력</h2>
      <ul className="flex flex-col gap-1.5 text-sm">
        {events.map(({ date, text }, index) => (
          <li key={index} className="flex gap-3">
            <span className="font-mono text-[13px] whitespace-nowrap text-muted">
              {formatDate(date)}
            </span>
            <span>{text}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
