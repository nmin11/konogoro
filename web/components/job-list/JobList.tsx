import type { ReactNode } from "react";
import type { JobListItem } from "@/lib/listing";
import { isNewPosting, recentChanges } from "@/lib/listing";
import { JobRow } from "./JobRow";

export function JobList({
  jobs,
  found,
  total,
  filtered,
  lastCollected,
  sort,
}: {
  /** The postings of this page. */
  jobs: JobListItem[];
  /** How many postings the filters leave, over all pages. */
  found: number;
  total: number;
  filtered: boolean;
  lastCollected: string | null;
  /** The sort control, at the end of the count line. */
  sort: ReactNode;
}) {
  return (
    <div className="flex min-w-0 flex-col">
      <div className="flex flex-wrap items-center justify-between gap-3 border-t-2 border-b border-t-ink border-b-line py-3">
        <span aria-live="polite">
          <strong>{found.toLocaleString("ko-KR")}건</strong>
          {filtered && (
            <span className="text-muted">
              {" "}
              · 전체 {total.toLocaleString("ko-KR")}건 중
            </span>
          )}
        </span>
        {sort}
      </div>

      {jobs.length === 0 ? (
        <p className="py-10 text-muted">
          {filtered
            ? "조건에 맞는 공고가 없습니다."
            : "지금 열려 있는 공고가 없습니다."}
        </p>
      ) : (
        jobs.map((job) => (
          <JobRow
            key={job.job_id}
            job={job}
            isNew={isNewPosting(job, lastCollected)}
            recent={recentChanges(job, lastCollected)}
          />
        ))
      )}
    </div>
  );
}
