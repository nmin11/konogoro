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
      <select
        id="sort"
        value={sort}
        onChange={(event) => onChange(event.target.value as SortKey)}
        className="h-11 rounded-[10px] border border-control bg-white px-2.5 text-sm text-ink"
      >
        {SORTS.map((key) => (
          <option key={key} value={key}>
            {SORT_LABEL[key]}
          </option>
        ))}
      </select>
    </div>
  );
}
