import type { JobListItem } from "./listing";
import type { Role } from "./types";

/**
 * The role choices offered as a filter, each covering one or more roles.
 * Game roles go together: client, server and the rest.
 * Postings of every other role show only unfiltered.
 */
export const ROLE_FILTERS = {
  backend: ["backend"],
  frontend: ["frontend"],
  mobile: ["mobile"],
  infra: ["infra"],
  data: ["data"],
  ai: ["ai"],
  game: ["game_client", "game_server", "game_other"],
} as const satisfies Record<string, readonly Role[]>;

export type RoleFilter = keyof typeof ROLE_FILTERS;

const ROLE_FILTER_KEYS = Object.keys(ROLE_FILTERS) as RoleFilter[];

const inRoleFilter = (filter: RoleFilter, role: Role): boolean =>
  (ROLE_FILTERS[filter] as readonly Role[]).includes(role);

/**
 * Programming languages offered as a filter, as the extraction names them.
 * Markup, query and shader languages are left out.
 * The list moves to the stack dictionary once that has families.
 */
export const LANGUAGES = [
  "C",
  "C++",
  "C#",
  "Dart",
  "Go",
  "Java",
  "JavaScript",
  "Kotlin",
  "PHP",
  "Python",
  "Ruby",
  "Rust",
  "Scala",
  "Swift",
  "TypeScript",
] as const;

export const SORTS = ["posted", "salary"] as const;
export type SortKey = (typeof SORTS)[number];

/** The state of the list screen. It lives in the address, so a view can be shared. */
export interface ListQuery {
  roles: RoleFilter[];
  languages: string[];
  remote: boolean;
  inHouse: boolean;
  sort: SortKey;
  page: number;
}

export const DEFAULT_QUERY: ListQuery = {
  roles: [],
  languages: [],
  remote: false,
  inHouse: false,
  sort: "posted",
  page: 1,
};

export function isFiltered(query: ListQuery): boolean {
  return (
    query.roles.length > 0 ||
    query.languages.length > 0 ||
    query.remote ||
    query.inHouse
  );
}

/** Unknown names and values in the address are dropped, not errors. */
export function parseQuery(search: string): ListQuery {
  const params = new URLSearchParams(search);
  const among = <T extends string>(name: string, allowed: readonly T[]) =>
    allowed.filter((value) => params.getAll(name).includes(value));
  const page = Number(params.get("page"));
  return {
    roles: among("role", ROLE_FILTER_KEYS),
    languages: among("lang", LANGUAGES),
    remote: params.get("remote") === "1",
    inHouse: params.get("inhouse") === "1",
    sort: among("sort", SORTS)[0] ?? "posted",
    page: Number.isInteger(page) && page > 1 ? page : 1,
  };
}

/** "" for the default view, else "?role=backend&lang=Go&page=2". */
export function toSearch(query: ListQuery): string {
  const params = new URLSearchParams();
  for (const role of query.roles) params.append("role", role);
  for (const language of query.languages) params.append("lang", language);
  if (query.remote) params.set("remote", "1");
  if (query.inHouse) params.set("inhouse", "1");
  if (query.sort !== "posted") params.set("sort", query.sort);
  if (query.page > 1) params.set("page", String(query.page));
  const search = params.toString();
  return search ? `?${search}` : "";
}

/**
 * The technologies a posting requires:
 * the ones it names outright and the ones it accepts one of.
 */
export function requiredStack(
  job: Pick<JobListItem, "stack_required" | "stack_any_of">,
): Set<string> {
  return new Set([...job.stack_required, ...job.stack_any_of.flat()]);
}

/** Within one filter any chosen value is enough; across filters all must hold. */
export function matches(job: JobListItem, query: ListQuery): boolean {
  if (
    query.roles.length > 0 &&
    !query.roles.some((filter) => inRoleFilter(filter, job.role))
  ) {
    return false;
  }
  if (query.remote && job.remote !== "partial" && job.remote !== "full") {
    return false;
  }
  if (query.inHouse && job.engagement !== "in_house") return false;
  if (query.languages.length > 0) {
    const stack = requiredStack(job);
    if (!query.languages.some((language) => stack.has(language))) return false;
  }
  return true;
}

/**
 * The top of the pay range in 만 엔 a year, for ordering only.
 * A monthly figure counts twelve times; bonuses are unknown either way.
 */
export function payCeiling(job: JobListItem): number | null {
  const first = (...values: (number | "unknown")[]) =>
    values.find((value): value is number => value !== "unknown") ?? null;
  const annual = first(job.salary_max, job.salary_min);
  if (annual !== null) return annual;
  const monthly = first(job.salary_monthly_max, job.salary_monthly_min);
  return monthly === null ? null : monthly * 12;
}

/**
 * jobs arrive newest first, and that order breaks ties.
 * Postings without a pay figure go last.
 */
export function applyQuery(jobs: JobListItem[], query: ListQuery): JobListItem[] {
  const found = jobs.filter((job) => matches(job, query));
  if (query.sort !== "salary") return found;
  return found
    .map((job) => ({ job, pay: payCeiling(job) ?? -1 }))
    .sort((a, b) => b.pay - a.pay)
    .map(({ job }) => job);
}

export interface Count<T extends string> {
  value: T;
  count: number;
}

export function roleCounts(jobs: JobListItem[]): Count<RoleFilter>[] {
  return ROLE_FILTER_KEYS.map((filter) => ({
    value: filter,
    count: jobs.filter((job) => inRoleFilter(filter, job.role)).length,
  }));
}

/** Languages some posting requires, most required first. */
export function languageCounts(jobs: JobListItem[]): Count<string>[] {
  const stacks = jobs.map(requiredStack);
  return LANGUAGES.map((language) => ({
    value: language as string,
    count: stacks.filter((stack) => stack.has(language)).length,
  }))
    .filter(({ count }) => count > 0)
    .sort((a, b) => b.count - a.count);
}
