import type { ReactNode } from "react";
import type { Count, ListQuery, RoleFilter } from "@/lib/filters";
import { isFiltered } from "@/lib/filters";
import { ROLE_FILTER_LABEL } from "@/lib/labels";

const LEGEND_CLASS = "mb-1 p-0 font-mono text-xs text-muted";
const FIGURE_CLASS = "font-mono text-[13px] text-muted";

function Group({
  legend,
  first = false,
  children,
}: {
  legend: string;
  first?: boolean;
  children: ReactNode;
}) {
  // The rule sits on a wrapper: on the fieldset itself it would run through the legend.
  return (
    <div className={first ? "" : "border-t border-line pt-4"}>
      <fieldset className="m-0 flex flex-col border-0 p-0">
        <legend className={LEGEND_CLASS}>{legend}</legend>
        {children}
      </fieldset>
    </div>
  );
}

function Check({
  checked,
  onChange,
  label,
  figure,
  mono = false,
}: {
  checked: boolean;
  onChange: (checked: boolean) => void;
  label: string;
  figure?: string;
  mono?: boolean;
}) {
  return (
    <label className="flex min-h-11 items-center gap-2.5">
      <input
        type="checkbox"
        checked={checked}
        onChange={(event) => onChange(event.target.checked)}
        className="size-4.5 accent-accent"
      />
      <span className={`flex-auto ${mono ? "font-mono text-sm" : ""}`}>{label}</span>
      {figure && <span className={FIGURE_CLASS}>{figure}</span>}
    </label>
  );
}

const toggled = <T,>(values: T[], value: T, on: boolean): T[] =>
  on ? [...values, value] : values.filter((other) => other !== value);

/** The filter column. Every change goes up as a whole new query. */
export function JobFilters({
  query,
  onChange,
  roles,
  languages,
  total,
}: {
  query: ListQuery;
  onChange: (query: ListQuery) => void;
  roles: Count<RoleFilter>[];
  languages: Count<string>[];
  /** All open postings: what the language shares are of. */
  total: number;
}) {
  const share = (count: number) =>
    total > 0 ? `${count} · ${Math.round((count / total) * 100)}%` : `${count}`;

  return (
    <form
      aria-label="공고 필터"
      onSubmit={(event) => event.preventDefault()}
      className="flex flex-[1_1_220px] flex-col gap-5 border-t-2 border-ink pt-4"
    >
      <Group legend="직군" first>
        {roles.map(({ value, count }) => (
          <Check
            key={value}
            label={ROLE_FILTER_LABEL[value]}
            figure={String(count)}
            checked={query.roles.includes(value)}
            onChange={(on) =>
              onChange({ ...query, roles: toggled(query.roles, value, on) })
            }
          />
        ))}
      </Group>

      <Group legend="조건">
        <Check
          label="원격 근무 가능"
          checked={query.remote}
          onChange={(remote) => onChange({ ...query, remote })}
        />
        <Check
          label="자사 서비스만"
          checked={query.inHouse}
          onChange={(inHouse) => onChange({ ...query, inHouse })}
        />
      </Group>

      <Group legend="필수 언어 (공고 수 · 전체 중 비율)">
        {languages.map(({ value, count }) => (
          <Check
            key={value}
            mono
            label={value}
            figure={share(count)}
            checked={query.languages.includes(value)}
            onChange={(on) =>
              onChange({ ...query, languages: toggled(query.languages, value, on) })
            }
          />
        ))}
      </Group>

      {isFiltered(query) && (
        <button
          type="button"
          onClick={() =>
            onChange({
              ...query,
              roles: [],
              languages: [],
              remote: false,
              inHouse: false,
            })
          }
          className="self-start rounded-full border border-control px-4 py-2.5 text-sm font-medium"
        >
          필터 지우기
        </button>
      )}
    </form>
  );
}
