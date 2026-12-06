import type { JobSummary } from "@/lib/types";
import { lastCollectedAt, pageCount, pageOf } from "@/lib/listing";
import { JobList } from "./JobList";
import { JobListHeader } from "./JobListHeader";
import { Pagination } from "./Pagination";

/**
 * The list screen at one page number. /jobs/ and /jobs/page/<n>/ both render it.
 * The canvas's filter column joins here in W3.
 */
export function JobListView({ jobs, page }: { jobs: JobSummary[]; page: number }) {
  const lastCollected = lastCollectedAt(jobs);
  const companies = new Set(jobs.map((job) => job.company)).size;

  return (
    <>
      <JobListHeader lastCollected={lastCollected} />
      <div className="mx-auto max-w-280 px-6 pb-16">
        <JobList
          jobs={pageOf(jobs, page)}
          total={jobs.length}
          companies={companies}
          lastCollected={lastCollected}
        />
        <Pagination page={page} pages={pageCount(jobs.length)} />
      </div>
    </>
  );
}
