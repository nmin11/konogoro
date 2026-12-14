import Link from "next/link";
import type { JobDetail } from "@/lib/types";
import type { RecentChange } from "@/lib/listing";
import { JobStatusPills } from "@/components/shared/JobStatusPills";
import {
  companyName,
  formatEngagement,
  formatLocation,
  formatRemote,
  splitTitle,
} from "@/lib/format";

export function JobHeader({
  job,
  isNew,
  recent,
}: {
  job: JobDetail;
  isNew: boolean;
  recent: RecentChange[];
}) {
  const { company, extracted } = job;
  const title = splitTitle({
    title_ko: job.translation.title_ko,
    title_ja: extracted.title_ja,
  });
  const meta = [
    companyName(company.name),
    company.category,
    formatEngagement(extracted),
    formatLocation(extracted),
    formatRemote(extracted, company),
  ].filter(Boolean);

  return (
    <div className="mx-auto flex max-w-280 flex-col gap-3 px-6 pt-8">
      <Link href="/jobs/" className="self-start py-2.5 text-sm text-muted">
        ← 공고 목록
      </Link>
      <div className="flex flex-wrap items-center gap-2">
        <JobStatusPills
          status={job.status}
          isNew={isNew}
          closesAt={extracted.closes_at}
          recent={recent}
        />
        <span className="text-sm text-muted">{meta.join(" · ")}</span>
      </div>
      <h1 className="text-[28px] leading-[1.3] font-bold tracking-[-0.03em] sm:text-[36px]">
        {title.ko}
      </h1>
      {title.ko !== title.ja && (
        <p className="text-[15px] text-muted">
          원제: <span lang="ja">{title.ja}</span>
        </p>
      )}
      {extracted.hiring_entity && (
        <p className="text-[15px] text-muted">
          모집 법인: <span lang="ja">{extracted.hiring_entity}</span>
        </p>
      )}
    </div>
  );
}
