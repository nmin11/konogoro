import type { SortKey } from "@/lib/filters";
import { SORTS } from "@/lib/filters";

const SORT_LABEL: Record<SortKey, string> = {
  posted: "최근 게시순",
  salary: "연봉 상한순",
};

export function JobSort({
  sort,
  onChange,
}: {
  sort: SortKey;
  onChange: (sort: SortKey) => void;
}) {
  return (
    <div className="flex items-center gap-2">
      <label htmlFor="sort" className="text-[13px] text-muted">
        정렬
      </label>
      <div className="relative">
        <select
          id="sort"
          value={sort}
          onChange={(event) => onChange(event.target.value as SortKey)}
          className="h-11 appearance-none rounded-[10px] border border-control bg-white pr-10 pl-4 text-sm text-ink"
        >
          {SORTS.map((key) => (
            <option key={key} value={key}>
              {SORT_LABEL[key]}
            </option>
          ))}
        </select>
        <svg
          aria-hidden="true"
          viewBox="0 0 12 12"
          className="pointer-events-none absolute top-1/2 right-4 size-3 -translate-y-1/2 text-muted"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.5"
        >
          <path d="M2.5 4.5 6 8l3.5-3.5" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </div>
    </div>
  );
}
