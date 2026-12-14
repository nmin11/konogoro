import Link from "next/link";
import type { JobSummary } from "@/lib/types";
import { EmploymentPill } from "@/components/shared/EmploymentPill";
import { Pill } from "@/components/shared/Pill";
import {
  companyName,
  formatEngagement,
  formatLocation,
  formatMonthDay,
  formatPay,
  japaneseLevelText,
  splitTitle,
  unstatedJapaneseText,
} from "@/lib/format";
import { newSince } from "@/lib/listing";

const STACK_LIMIT = 3;

const HEAD_CLASS = "border-b border-line px-3 py-2.5 font-normal";
const CELL_CLASS = "border-b border-line px-3 py-3.5";
const MONO_CLASS = "font-mono text-[13px]";

function Row({ job }: { job: JobSummary }) {
  const japanese = japaneseLevelText(job);
  const meta = [
    companyName(job.company),
    job.company_category,
    formatEngagement(job),
    formatLocation(job),
  ].filter(Boolean);
  const since = newSince(job);
  return (
    <tr>
      <td className={`${CELL_CLASS} pl-0`}>
        <div className="flex flex-wrap items-center gap-2">
          <Link
            href={`/jobs/${job.job_id}/`}
            prefetch={false}
            className="font-bold"
          >
            {splitTitle(job).ko}
          </Link>
          {job.status === "closed" && <Pill tone="outline">마감</Pill>}
          <EmploymentPill type={job.employment_type} />
        </div>
        <div className="text-[13px] text-muted">{meta.join(" · ")}</div>
      </td>
      <td className={`${CELL_CLASS} ${MONO_CLASS}`}>
        {job.stack_required.slice(0, STACK_LIMIT).join(" · ") || "—"}
      </td>
      <td className={CELL_CLASS}>
        {japanese ?? unstatedJapaneseText(job.language)}
      </td>
      <td className={`${CELL_CLASS} ${MONO_CLASS}`}>
        {formatPay(job) ?? "비공개"}
      </td>
      <td className={`${CELL_CLASS} ${MONO_CLASS} pr-0 text-muted`}>
        {since ? formatMonthDay(since) : "—"}
      </td>
    </tr>
  );
}

/** The postings that went up in the week, newest first. */
export function NewJobsTable({ jobs }: { jobs: JobSummary[] }) {
  return (
    <section className="flex flex-col gap-4">
      <div className="flex flex-wrap items-baseline justify-between gap-3">
        <h2 className="text-[28px] leading-[1.35] font-bold tracking-[-0.02em]">
          새 공고
        </h2>
        <Link href="/jobs/" className="py-2.5 font-medium">
          전체 공고 보기 →
        </Link>
      </div>
      <p className="text-muted">
        일본어 원문을 한국어로 옮겨 정리했습니다. 각 공고에서 기업의 원문
        페이지로 이동할 수 있습니다.
      </p>
      {jobs.length === 0 ? (
        <p className="border-t border-rule py-10 text-muted">
          이 주에 새로 올라온 공고가 없습니다.
        </p>
      ) : (
        <div className="overflow-x-auto border-t border-rule">
          <table className="w-full min-w-190 border-collapse">
            <thead>
              <tr className="text-left font-mono text-xs text-muted">
                <th scope="col" className={`${HEAD_CLASS} pl-0`}>
                  기업 · 포지션
                </th>
                <th scope="col" className={HEAD_CLASS}>
                  필수 스택
                </th>
                <th scope="col" className={HEAD_CLASS}>
                  일본어
                </th>
                <th scope="col" className={HEAD_CLASS}>
                  연봉
                </th>
                <th scope="col" className={`${HEAD_CLASS} pr-0`}>
                  게시
                </th>
              </tr>
            </thead>
            <tbody>
              {jobs.map((job) => (
                <Row key={job.job_id} job={job} />
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
