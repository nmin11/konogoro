import type { Metadata } from "next";
import { BenefitChips } from "@/components/job-detail/BenefitChips";
import { ChangeHistory } from "@/components/job-detail/ChangeHistory";
import { DetailSection } from "@/components/job-detail/DetailSection";
import { JobGlance } from "@/components/job-detail/JobGlance";
import { JobHeader } from "@/components/job-detail/JobHeader";
import { PayStructure } from "@/components/job-detail/PayStructure";
import { JobSummary } from "@/components/job-detail/JobSummary";
import { RequirementList } from "@/components/job-detail/RequirementList";
import { SourceLink } from "@/components/job-detail/SourceLink";
import { SourceQuote } from "@/components/job-detail/SourceQuote";
import { StackChips } from "@/components/job-detail/StackChips";
import { TranslationNotice } from "@/components/job-detail/TranslationNotice";
import { getJob, listJobs } from "@/lib/data";
import {
  companyName,
  formatDate,
  formatEngagement,
  quotesFor,
  splitTitle,
} from "@/lib/format";
import { isNewPosting, lastCollectedAt, recentChanges } from "@/lib/listing";

type Props = { params: Promise<{ id: string }> };

export const dynamicParams = false;

export async function generateStaticParams() {
  return (await listJobs()).map((job) => ({ id: job.job_id }));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const job = await getJob((await params).id);
  const title = splitTitle({
    title_ko: job.translation.title_ko,
    title_ja: job.extracted.title_ja,
  });
  return {
    title: `${title.ko} (${companyName(job.company.name)})`,
    description: job.translation.summary_ko?.text,
  };
}

export default async function JobDetailPage({ params }: Props) {
  const job = await getJob((await params).id);
  const { extracted, translation } = job;
  const sourceUrl = job.sources[0].url;
  const factsOnly = job.disclosure === "facts";
  const required = translation.required_ko ?? [];
  const preferred = translation.preferred_ko ?? [];
  const persona = translation.persona_ko ?? [];
  const quotes = [
    {
      keyword: "일본어",
      sentences: extracted.japanese_source_text,
    },
    {
      keyword: "영어",
      sentences: extracted.english_source_text,
    },
  ];
  const engagement = formatEngagement(extracted);
  const engagementQuotes = engagement ? (extracted.engagement_source_text ?? []) : [];
  const jobs = await listJobs();
  const lastCollected = lastCollectedAt(jobs);
  const isNew = isNewPosting(
    { ...job, posted_at: extracted.posted_at },
    lastCollected,
  );
  const summary = jobs.find((listed) => listed.job_id === job.job_id);
  const recent = summary ? recentChanges(summary, lastCollected) : [];

  return (
    <div className="text-base leading-[1.7]">
      <JobHeader job={job} isNew={isNew} recent={recent} />
      <TranslationNotice sourceUrl={sourceUrl} disclosure={job.disclosure} />

      <div className="mx-auto flex max-w-280 flex-wrap items-start gap-12 px-6 pt-10 pb-16">
        <article className="flex min-w-0 flex-[999_1_560px] flex-col gap-9">
          {translation.summary_ko ? (
            <JobSummary summary={translation.summary_ko} />
          ) : (
            <DetailSection title="업무 내용">
              <p className="text-muted">
                {factsOnly
                  ? "번역을 제공하지 않는 공고입니다. 업무 내용은 원문에서 확인해 주세요."
                  : "마감된 공고라 번역 본문을 제공하지 않습니다."}
              </p>
            </DetailSection>
          )}

          {required.length > 0 && (
            <RequirementList
              title="필수 요건"
              items={required}
              quotes={quotesFor("required", quotes, required, preferred)}
            />
          )}

          {preferred.length > 0 && (
            <RequirementList
              title="우대 요건"
              items={preferred}
              quotes={quotesFor("preferred", quotes, required, preferred)}
            />
          )}

          {persona.length > 0 && <RequirementList title="인재상" items={persona} />}

          {extracted.overseas_source_text.length + extracted.visa_source_text.length >
            0 && (
              <DetailSection title="해외 지원과 비자">
                <SourceQuote
                  label="해외 지원의 원문 표현"
                  sentences={extracted.overseas_source_text}
                />
                <SourceQuote
                  label="비자의 원문 표현"
                  sentences={extracted.visa_source_text}
                />
              </DetailSection>
            )}

          <PayStructure job={job} />

          {engagementQuotes.length > 0 && (
            <DetailSection title="사업 형태">
              <p>{engagement}</p>
              <SourceQuote sentences={engagementQuotes} />
            </DetailSection>
          )}

          {translation.process_ko && (
            <DetailSection title="전형 절차">
              <p>{translation.process_ko}</p>
            </DetailSection>
          )}

          <div className="border-t border-line pt-5 font-mono text-xs text-muted">
            수집 {formatDate(job.first_seen_at)} · {factsOnly ? "정리" : "번역"}{" "}
            {formatDate(job.extracted_at)}
          </div>
        </article>

        <aside aria-label="공고 요약" className="flex flex-[1_1_280px] flex-col gap-5">
          <JobGlance job={job} />
          <StackChips stack={extracted} />
          <BenefitChips benefits={extracted.benefits} />
          <ChangeHistory job={job} />
          <SourceLink sources={job.sources} />
        </aside>
      </div>
    </div>
  );
}
