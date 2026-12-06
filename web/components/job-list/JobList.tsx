import type { JobSummary } from "@/lib/types";
import { isNewPosting } from "@/lib/listing";
import { JobRow } from "./JobRow";

export function JobList({
  jobs,
  total,
  companies,
  lastCollected,
}: {
  /** The postings of this page. */
  jobs: JobSummary[];
  total: number;
  companies: number;
  lastCollected: string | null;
}) {
  return (
    <div className="flex min-w-0 flex-col">
      <div className="border-t-2 border-b border-t-ink border-b-line py-3">
        <strong>{total.toLocaleString("ko-KR")}건</strong>{" "}
        <span className="text-muted">· 기업 {companies}곳 · 최근 게시순</span>
      </div>

      {jobs.length === 0 ? (
        <p className="py-10 text-muted">지금 열려 있는 공고가 없습니다.</p>
      ) : (
        jobs.map((job) => (
          <JobRow
            key={job.job_id}
            job={job}
            isNew={isNewPosting(job, lastCollected)}
          />
        ))
      )}
    </div>
  );
}
