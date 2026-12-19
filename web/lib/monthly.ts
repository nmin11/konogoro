import { ROLE_FILTER_LABEL, ROLE_LABEL } from "./labels";
import type {
  Engagement,
  ExperienceBand,
  LanguageNeed,
  MonthlyReport,
  MonthlyRole,
} from "./types";

/** In the order the report shows them, the collector's ROLE_GROUPS. */
export const MONTHLY_ROLE_LABEL: Record<MonthlyRole | "other", string> = {
  backend: ROLE_LABEL.backend,
  frontend: ROLE_LABEL.frontend,
  fullstack: ROLE_LABEL.fullstack,
  mobile: ROLE_LABEL.mobile,
  infra: ROLE_LABEL.infra,
  security: ROLE_LABEL.security,
  data: ROLE_LABEL.data,
  ai: ROLE_LABEL.ai,
  embedded: ROLE_LABEL.embedded,
  game: ROLE_FILTER_LABEL.game,
  qa: ROLE_LABEL.qa,
  corporate_it: ROLE_LABEL.corporate_it,
  erp: ROLE_LABEL.erp,
  fde: ROLE_LABEL.fde,
  pm: ROLE_LABEL.pm,
  manager: ROLE_LABEL.manager,
  other: "그 밖의 직군",
};

export const MONTHLY_ROLES = (
  Object.keys(MONTHLY_ROLE_LABEL) as (MonthlyRole | "other")[]
).filter((role): role is MonthlyRole => role !== "other");

export const EXPERIENCE_LABEL: Record<ExperienceBand, string> = {
  none: "경력 불문",
  "1-2": "1–2년",
  "3-4": "3–4년",
  "5+": "5년 이상",
};

export const MONTHLY_ENGAGEMENT_LABEL: Record<Engagement, string> = {
  in_house: "자사 서비스",
  contracted: "수탁 개발",
  onsite: "고객사 상주 (SES · 파견)",
  unknown: "알 수 없음",
};

/** Lightest need first: what a reader without Japanese can apply to comes first. */
export const LANGUAGE_NEED: Record<
  LanguageNeed,
  { label: string; fill: string; onFill: string }
> = {
  no_japanese: { label: "일본어 없이 가능", fill: "var(--color-need-1)", onFill: "var(--color-on-need-1)" },
  either: { label: "일본어나 영어 중 하나", fill: "var(--color-need-2)", onFill: "var(--color-on-need-2)" },
  conversational: { label: "일본어 일상 회화", fill: "var(--color-need-3)", onFill: "var(--color-on-need-3)" },
  business: { label: "일본어 비즈니스 이상", fill: "var(--color-need-4)", onFill: "var(--color-on-need-4)" },
  unstated_en: { label: "수준 미기재 · 영어로 쓴 공고", fill: "var(--color-need-5)", onFill: "var(--color-on-need-5)" },
  unstated_ja: { label: "수준 미기재 · 일본어로 쓴 공고", fill: "var(--color-need-6)", onFill: "var(--color-on-need-6)" },
};

const SOURCE_LABEL: Record<string, string> = {
  company_pages: "기업 채용 페이지",
  green: "Green",
  forkwell: "Forkwell",
  japandev: "Japan Dev",
};

export function sourceLabel(source: string): string {
  return SOURCE_LABEL[source] ?? source;
}

export function monthlyPath(report: Pick<MonthlyReport, "month">): string {
  return `/monthly/${report.month}/`;
}

/** "2026-12" → "2026년 12월". */
export function formatMonth(month: string): string {
  return `${month.slice(0, 4)}년 ${Number(month.slice(5, 7))}월`;
}

/** "2026-11" → "11월". */
export function shortMonth(month: string): string {
  return `${Number(month.slice(5, 7))}월`;
}

export function formatCount(count: number): string {
  return `${count.toLocaleString("ko-KR")}건`;
}

export function share(count: number, total: number): number {
  return total > 0 ? (100 * count) / total : 0;
}

export function formatShare(count: number, total: number): string {
  return `${Math.round(share(count, total))}%`;
}

export type Delta = { text: string; direction: "up" | "down" | "flat" };

/** The change of a share from the month before, in percentage points. */
export function shareDelta(
  count: number,
  total: number,
  previous: number,
  previousTotal: number,
): Delta | null {
  if (total === 0 || previousTotal === 0) return null;
  const change = share(count, total) - share(previous, previousTotal);
  if (Math.abs(change) < 0.05) return { text: "변동 없음", direction: "flat" };
  return {
    text: `${change > 0 ? "+" : "−"}${Math.abs(change).toFixed(1)}%p`,
    direction: change > 0 ? "up" : "down",
  };
}

/** Amounts are in units of 10,000 yen. */
export function formatManYen(amount: number | null): string {
  return amount === null
    ? "–"
    : `${Math.round(amount).toLocaleString("ko-KR")}만 엔`;
}

/** Postings a reader can apply to without Japanese. */
export function withoutJapanese(report: MonthlyReport): number {
  return report.language.needs
    .filter(({ key }) => key === "no_japanese" || key === "either")
    .reduce((sum, { count }) => sum + count, 0);
}

/** One line for the page description. */
export function monthlySummary(report: MonthlyReport): string {
  return report.text.lead;
}
