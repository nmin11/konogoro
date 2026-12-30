import type { Company, Extracted, JobFacts, PostingLanguage, Unknown } from "./types";
import {
  ENGAGEMENT_LABEL,
  JAPANESE_LABEL,
  REMOTE_LABEL,
  locationLabel,
} from "./labels";

export function formatDate(isoDate: string): string {
  return isoDate.slice(0, 10).replaceAll("-", ".");
}

export function formatMonthDay(isoDate: string): string {
  return isoDate.slice(5, 10).replace("-", ".");
}

/** Amounts are in units of 10,000 yen (만 엔), as written in the posting. */
export function formatAmountRange(
  min: number | Unknown,
  max: number | Unknown,
): string | null {
  const amount = (value: number) => value.toLocaleString("ko-KR");
  if (min !== "unknown" && max !== "unknown") {
    return min === max
      ? `${amount(min)}만 엔`
      : `${amount(min)} ~ ${amount(max)}만 엔`;
  }
  if (min !== "unknown") return `${amount(min)}만 엔 이상`;
  if (max !== "unknown") return `${amount(max)}만 엔 이하`;
  return null;
}

/** A monthly amount small enough to read in yen. */
export function formatYenRange(
  min: number | Unknown,
  max: number | Unknown,
): string | null {
  const yen = (value: number) => Math.round(value * 10000).toLocaleString("ko-KR");
  if (min !== "unknown" && max !== "unknown") {
    return min === max ? `${yen(min)}엔` : `${yen(min)} ~ ${yen(max)}엔`;
  }
  if (min !== "unknown") return `${yen(min)}엔 이상`;
  if (max !== "unknown") return `${yen(max)}엔 이하`;
  return null;
}

/** Annual salary when the posting gives one, otherwise the monthly figure. */
export function formatPay(
  job: Pick<
    JobFacts,
    "salary_min" | "salary_max" | "salary_monthly_min" | "salary_monthly_max"
  >,
): string | null {
  const annual = formatAmountRange(job.salary_min, job.salary_max);
  if (annual) return annual;
  const monthly = formatAmountRange(
    job.salary_monthly_min,
    job.salary_monthly_max,
  );
  return monthly ? `월 ${monthly}` : null;
}

type PayStructure = Pick<
  Extracted,
  | "fixed_overtime"
  | "fixed_overtime_hours"
  | "fixed_overtime_pay_min"
  | "fixed_overtime_pay_max"
  | "bonus"
  | "bonus_times"
  | "bonus_months"
>;

/** A yes with what the posting says about it, a plain yes or no otherwise, null when it says nothing. */
function statedWith(answer: "yes" | "no" | Unknown, details: (string | null)[]) {
  if (answer === "unknown") return null;
  if (answer === "no") return "없음";
  return details.filter(Boolean).join(" · ") || "있음";
}

/** Fixed overtime pay: the hours a month it covers and its monthly amount. */
export function formatFixedOvertime(job: PayStructure): string | null {
  return statedWith(job.fixed_overtime, [
    job.fixed_overtime_hours === "unknown" ? null : `월 ${job.fixed_overtime_hours}시간분`,
    formatYenRange(job.fixed_overtime_pay_min, job.fixed_overtime_pay_max),
  ]);
}

/** Bonus: how many times a year and how many months of pay. */
export function formatBonus(job: PayStructure): string | null {
  return statedWith(job.bonus, [
    job.bonus_times === "unknown"
      ? null
      : job.bonus_times === 0
        ? "정기 상여 없음"
        : `연 ${job.bonus_times}회`,
    job.bonus_months === "unknown" ? null : `${job.bonus_months}개월분`,
  ]);
}

/**
 * The required Japanese level in a word or two, or null when the posting states none.
 * "일본어 또는 영어" covers postings that accept either language.
 */
export function japaneseLevelText(
  job: Pick<JobFacts, "language_either" | "japanese_level" | "jlpt_min">,
): string | null {
  if (job.language_either === "yes") return "일본어 또는 영어";
  if (job.japanese_level === "unknown") return null;
  const jlpt = job.jlpt_min === "unknown" ? "" : ` (${job.jlpt_min})`;
  return `${JAPANESE_LABEL[job.japanese_level]}${jlpt}`;
}

/**
 * What stands in when a posting states no Japanese level.
 * A posting written in Japanese still expects Japanese, so it must not read as "none asked".
 */
export function unstatedJapaneseText(language: PostingLanguage): string {
  return language === "ja"
    ? "일본어 수준 미기재"
    : "영어 공고 · 일본어 요건 미기재";
}

/** A company's name without 株式会社, which most carry and none is told apart by. */
export function companyName(name: string): string {
  return name.replace(/\s*(株式会社|\(株\)|（株）|㈱)\s*/g, " ").trim() || name;
}

export function formatLocation(job: Pick<JobFacts, "location">): string | null {
  return job.location.length > 0
    ? job.location.map(locationLabel).join(", ")
    : null;
}

/**
 * Remote work as the posting states it.
 * The company-wide policy stands in only when the posting says nothing,
 * and is marked as such.
 */
export function formatRemote(
  job: Pick<JobFacts, "remote">,
  company?: Company,
): string | null {
  if (job.remote !== "unknown") return REMOTE_LABEL[job.remote];
  return company?.remote ? `${REMOTE_LABEL[company.remote]} (회사 기준)` : null;
}

/** Whose work the position does, or null when the posting does not say. */
export function formatEngagement(job: Pick<JobFacts, "engagement">): string | null {
  const engagement = job.engagement ?? "unknown";
  return engagement === "unknown" ? null : ENGAGEMENT_LABEL[engagement];
}

/**
 * title_ko carries the original in trailing parentheses.
 * Split it off so the two can be set apart.
 */
export function splitTitle(job: { title_ko: string; title_ja: string }): {
  ko: string;
  ja: string;
} {
  // The plain case first: an original with unbalanced brackets defeats the pattern below.
  const original = job.title_ja.trim();
  const plain = `(${original})`;
  if (job.title_ko.endsWith(plain) && job.title_ko.length > plain.length) {
    return { ko: job.title_ko.slice(0, -plain.length).trimEnd(), ja: original };
  }
  const match = job.title_ko.match(
    /^(.*\S)\s*\((?:원문:\s*)?([^()]*(?:\([^()]*\)[^()]*)*)\)$/,
  );
  if (match && match[2].trim() === job.title_ja.trim()) {
    return { ko: match[1], ja: job.title_ja };
  }
  return { ko: job.title_ko, ja: job.title_ja };
}

/** Sentences of the posting behind a requirement, e.g. the Japanese level. */
export interface RequirementQuote {
  /** The word that marks the requirement the sentences belong to. */
  keyword: string;
  sentences: string[];
}

const TRAILING_JAPANESE =
  /^(.*\S)\s*\(([^()]*[぀-ヿ一-鿿][^()]*(?:\([^()]*\)[^()]*)*)\)$/;

/**
 * A requirement carries the posting's own wording in trailing parentheses
 * when it was new to the dictionary. Drop it: "경험 (経験)" → 경험.
 * Parentheses without Japanese ("(3년 이상)") are part of the text.
 */
export function withoutOriginal(item: string): string {
  return item.match(TRAILING_JAPANESE)?.[1] ?? item;
}

/**
 * Which list a quote goes with: the one with an item that names its keyword,
 * required first. With no such item it goes under the required list.
 */
export function quotesFor(
  list: "required" | "preferred",
  quotes: RequirementQuote[],
  required: string[],
  preferred: string[],
): RequirementQuote[] {
  const names = (items: string[], keyword: string) =>
    items.some((item) => item.includes(keyword));
  return quotes.filter(({ keyword, sentences }) => {
    if (sentences.length === 0) return false;
    const home =
      !names(required, keyword) && names(preferred, keyword)
        ? "preferred"
        : "required";
    return home === list;
  });
}
