import { formatDate } from "@/lib/format";

export function JobListHeader({ lastCollected }: { lastCollected: string | null }) {
  return (
    <div className="mx-auto flex max-w-280 flex-wrap items-baseline justify-between gap-3 px-6 pt-10 pb-6">
      <div className="flex flex-col gap-1">
        <h1 className="text-[34px] leading-[1.3] font-bold tracking-[-0.02em]">
          공고
        </h1>
        <p className="text-muted">
          기업 채용 페이지에서 수집한 일본어 공고를 한국어로 옮겨 정리했습니다.
          각 공고에서 원문으로 이동할 수 있습니다.
        </p>
      </div>
      {lastCollected && (
        <span className="font-mono text-[13px] text-muted">
          마지막 수집 {formatDate(lastCollected)}
        </span>
      )}
    </div>
  );
}
