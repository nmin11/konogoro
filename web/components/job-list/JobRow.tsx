import Link from "next/link";
import type { JobListItem, RecentChange } from "@/lib/listing";
import { EmploymentPill } from "@/components/shared/EmploymentPill";
import { JobStatusPills } from "@/components/shared/JobStatusPills";
import {
  companyName,
  formatDate,
  formatEngagement,
  formatLocation,
  formatPay,
  formatRemote,
  japaneseLevelText,
  splitTitle,
  unstatedJapaneseText,
} from "@/lib/format";

const STACK_LIMIT = 5;

/** One posting in the list. The whole row opens the posting. */
export function JobRow({
  job,
  isNew,
  recent,
}: {
  job: JobListItem;
  isNew: boolean;
  recent: RecentChange[];
}) {
  const japanese = japaneseLevelText(job);
  const meta = [
    companyName(job.company),
    job.company_category,
    formatEngagement(job),
    formatLocation(job),
    formatRemote(job),
  ].filter(Boolean);

  return (
    <Link
      href={`/jobs/${job.job_id}/`}
      prefetch={false}
      className="flex flex-wrap items-start gap-x-6 gap-y-2 border-b border-line py-4 no-underline"
    >
      <div className="flex min-w-0 flex-[999_1_320px] flex-col gap-1">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-[17px] font-bold">{splitTitle(job).ko}</span>
          <JobStatusPills
            status={job.status}
            isNew={isNew}
            closesAt={job.closes_at}
            recent={recent}
          />
          <EmploymentPill type={job.employment_type} />
        </div>
        <div className="text-[13px] text-muted">{meta.join(" · ")}</div>
        {job.stack_required.length > 0 && (
          <div className="font-mono text-[13px]">
            {job.stack_required.slice(0, STACK_LIMIT).join(" · ")}
          </div>
        )}
      </div>

      <div className="flex flex-[1_1_200px] flex-col gap-0.5 font-mono text-[13px]">
        <span>
          {japanese ? `일본어 ${japanese}` : unstatedJapaneseText(job.language)}
        </span>
        <span>{formatPay(job) ?? "연봉 비공개"}</span>
        <span className="text-muted">
          {job.posted_at === "unknown"
            ? "게시일 미기재"
            : `${formatDate(job.posted_at)} 게시`}
        </span>
      </div>
    </Link>
  );
}
