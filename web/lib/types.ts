// Shapes of the published JSON (konogoro-data/published), schema version 10.
// Field meanings and allowed values: docs/schema.md.

export type Unknown = "unknown";

/** Seniority a posting names. */
export type Level = "junior" | "mid" | "senior" | "lead";

export type Role =
  | "backend"
  | "frontend"
  | "fullstack"
  | "mobile"
  | "game_client"
  | "game_server"
  | "game_other"
  | "embedded"
  | "infra"
  | "security"
  | "data"
  | "ai"
  | "qa"
  | "cre"
  | "fde"
  | "corporate_it"
  | "erp"
  | "manager"
  | "pm"
  | "open"
  | "other"
  | "not_engineering";

export type JapaneseLevel = "none" | "conversational" | "business" | "fluent" | Unknown;
export type EnglishLevel = "none" | "basic" | "business" | Unknown;
export type Jlpt = "N1" | "N2" | "N3" | "N4" | "N5" | Unknown;
export type YesNo = "yes" | "no";
export type YesNoUnknown = YesNo | Unknown;
export type VisaSupport = "yes" | "conditional" | "no" | Unknown;
export type Remote = "none" | "partial" | "full" | Unknown;
export type Engagement = "in_house" | "contracted" | "onsite" | Unknown;
export type RetirementPay = "yes" | "pension_only" | "no" | Unknown;
export type EmploymentType = "fulltime" | "contract" | "outsourcing" | "other";
export type Screening = "yes" | "conditional" | "not_listed" | "no" | Unknown;
export type Benefit =
  | "relocation"
  | "language"
  | "housing"
  | "equipment"
  | "learning"
  | "health"
  | "remote_allowance"
  | "stock"
  | "side_job"
  | "flextime"
  | "childcare"
  | "pension"
  | "meal"
  | "stock_purchase";

export type JobStatus = "open" | "closed";

/** The language a posting is written in, told by publish from the raw text. */
export type PostingLanguage = "ja" | "en";

/** Fields shared by the list entry and the detail's `extracted` block. */
export interface JobFacts {
  title_ja: string;
  hiring_entity: string | null;
  role: Role;
  /** Absent in postings extracted before schema 7. */
  level?: Level | Unknown;
  stack_required: string[];
  stack_preferred: string[];
  stack_any_of: string[][];
  experience_years_min: number | Unknown;
  japanese_level: JapaneseLevel;
  jlpt_min: Jlpt;
  japanese_preferred: YesNo;
  jlpt_preferred: Jlpt;
  english_level: EnglishLevel;
  toeic_min: number | Unknown;
  english_preferred: YesNo;
  toeic_preferred: number | Unknown;
  language_either: YesNo;
  overseas_application: YesNoUnknown;
  visa_support: VisaSupport;
  salary_min: number | Unknown;
  salary_max: number | Unknown;
  salary_monthly_min: number | Unknown;
  salary_monthly_max: number | Unknown;
  location: string[];
  remote: Remote;
  employment_type: EmploymentType;
  engagement?: Engagement;
  benefits: Benefit[];
  posted_at: string;
  closes_at: string;
  coding_test: Screening;
  tech_assignment: Screening;
  aptitude_test: Screening;
}

/**
 * How much of a posting is shown.
 * "facts": the source forbids copying or translating its postings,
 * so there is no translated body and no quoted sentence, and title_ko is the title as written.
 */
export type Disclosure = "full" | "facts";

/** One entry of published/jobs.json. */
export interface JobSummary extends JobFacts {
  job_id: string;
  source: string;
  status: JobStatus;
  closed_at: string | null;
  company: string;
  company_category: string;
  first_seen_at: string;
  baseline: boolean;
  language: PostingLanguage;
  disclosure: Disclosure;
  title_ko: string;
  /** The last day the posting came back after closing, if it ever did. */
  reopened_at: string | null;
  /** The last day its pay, or its Japanese requirement, changed. */
  salary_changed_at: string | null;
  japanese_changed_at: string | null;
}

export interface Company {
  name: string;
  category: string;
  major: boolean;
  careers_url: string | null;
  remote: Exclude<Remote, Unknown> | null;
  remote_source: string | null;
}

export interface JobSource {
  source: string;
  source_id: string;
  url: string;
  language: PostingLanguage;
}

export interface Extracted extends JobFacts {
  japanese_source_text: string[];
  english_source_text: string[];
  overseas_source_text: string[];
  visa_source_text: string[];
  tech_screening_source_text: string[];
  aptitude_source_text: string[];
  engagement_source_text?: string[];
  fixed_overtime: YesNoUnknown;
  fixed_overtime_hours: number | Unknown;
  fixed_overtime_pay_min: number | Unknown;
  fixed_overtime_pay_max: number | Unknown;
  fixed_overtime_source_text: string[];
  bonus: YesNoUnknown;
  bonus_times: number | Unknown;
  bonus_months: number | Unknown;
  bonus_source_text: string[];
  retirement_pay: RetirementPay;
  retirement_source_text: string[];
  pay_example_source_text: string[];
  new_benefits: string[];
  new_requirements: string[];
}

/** Closed and facts-only postings keep the title only; the translated body is dropped. */
export interface Translation {
  title_ko: string;
  summary_ko?: { text: string; points: string[] } | null;
  required_ko?: string[] | null;
  preferred_ko?: string[] | null;
  persona_ko?: string[] | null;
  process_ko?: string | null;
  /** What the posting says about the parts of its pay; null where it says nothing. */
  pay_ko?: {
    fixed_overtime: string | null;
    bonus: string | null;
    retirement: string | null;
    examples: string[];
  } | null;
}

type SalaryFields = Pick<
  JobFacts,
  "salary_min" | "salary_max" | "salary_monthly_min" | "salary_monthly_max"
>;
type JapaneseFields = Pick<JobFacts, "japanese_level" | "jlpt_min">;

/**
 * The posting's pay, or its Japanese requirement, read differently after its text changed.
 * before and after carry every field of the kind, changed or not.
 */
export type ChangeEvent =
  | { date: string; kind: "salary"; before: SalaryFields; after: SalaryFields }
  | {
    date: string;
    kind: "japanese";
    before: JapaneseFields;
    after: JapaneseFields;
  };

/** published/jobs/<job_id>.json */
export interface JobDetail {
  schema_version: number;
  job_id: string;
  status: JobStatus;
  closed_at: string | null;
  company: Company;
  first_seen_at: string;
  baseline: boolean;
  language: PostingLanguage;
  disclosure: Disclosure;
  /** Told even when the examples themselves are not published. */
  has_pay_example: boolean;
  /** More than one when the same posting is up in two languages. */
  sources: JobSource[];
  extracted_at: string;
  extraction_model: string;
  extracted: Extracted;
  translation: Translation;
  /** Earlier closures that ended with the posting back on the list. */
  reopenings: { closed_at: string; reopened_at: string }[];
  /** Oldest first. */
  changes: ChangeEvent[];
}

/** Something worth a line in a weekly report. */
export type NotableChange =
  | {
    /** One company put up several postings in the week. */
    kind: "posted_together";
    company: string;
    count: number;
  }
  | {
    /** Postings whose pay changed in the week; the rest of count only began or stopped stating it. */
    kind: "salary_changed";
    count: number;
    raised: number;
    lowered: number;
  }
  | {
    /** A role's share of the new postings, in percent, against the week before. */
    kind: "role_share";
    role: Role;
    share: number;
    previous: number;
  }
  | {
    /** New postings asking for business Japanese or better, in percent, and those needing none. */
    kind: "japanese";
    business: number;
    business_previous: number;
    not_needed: number;
    not_needed_previous: number;
  };

/** An article many developers bookmarked, named by a weekly or monthly report. */
export interface ReadArticle {
  url: string;
  title: string;
  title_ko?: string;
  site: string;
}

/**
 * published/reports/weekly/<start>.json: one finished week, Monday to Sunday in Japan.
 * Counted again on every publish, so the figures of a past week can still move.
 */
export interface WeeklyReport {
  start: string;
  end: string;
  /** Newest first. */
  new_job_ids: string[];
  closed_job_ids: string[];
  notable: NotableChange[];
  articles?: ReadArticle[];
}

/** A count for this month and the same count for the month before. */
export interface MonthlyPair<Key extends string = string> {
  key: Key;
  count: number;
  previous: number;
}

/** The roles a monthly report counts on their own; game roles go together. */
export type MonthlyRole =
  | "backend"
  | "frontend"
  | "fullstack"
  | "mobile"
  | "infra"
  | "security"
  | "data"
  | "ai"
  | "embedded"
  | "game"
  | "qa"
  | "corporate_it"
  | "erp"
  | "fde"
  | "pm"
  | "manager";

export type LanguageNeed =
  | "no_japanese"
  | "either"
  | "conversational"
  | "business"
  | "unstated_en"
  | "unstated_ja";

export type ExperienceBand = "none" | "1-2" | "3-4" | "5+";

/** Yearly pay in units of 10,000 yen, over the postings that state it. */
export interface MonthlySalary {
  count: number;
  stated: number;
  min_median: number | null;
  max_median: number | null;
}

/** The written part: drafted by a model from the numbers, checked by a person. */
export interface MonthlyText {
  title: string;
  lead: string;
  summary: string[];
  notes: {
    scale: string;
    language: string;
    pay: string;
    engagement: string;
    stack: Record<MonthlyRole, string>;
  };
}

/**
 * published/reports/monthly/<month>.json: one finished month in Japan.
 * New postings are counted against the month before;
 * language and sources are counted over what was open when the month ended.
 */
export interface MonthlyReport {
  month: string;
  start: string;
  end: string;
  previous_month: string;
  /** The month before began before collection did, so its counts are short. */
  previous_partial: boolean;
  new_count: number;
  previous_new_count: number;
  open_count: number;
  roles: MonthlyPair<MonthlyRole | "other">[];
  stacks: Record<
    MonthlyRole,
    {
      count: number;
      previous_count: number;
      techs: { name: string; count: number; previous: number }[];
    }
  >;
  language: {
    needs: { key: LanguageNeed; count: number }[];
    english_business: number;
    english_stated: number;
    overseas_yes: number;
    overseas_stated: number;
    visa_yes: number;
    visa_stated: number;
  };
  experience: {
    stated: number;
    previous_stated: number;
    bands: MonthlyPair<ExperienceBand>[];
  };
  salary: {
    all: MonthlySalary;
    roles: ({ key: MonthlyRole } & MonthlySalary)[];
  };
  engagement: MonthlyPair<Engagement>[];
  companies: {
    company: string;
    count: number;
    roles: Role[];
    engagement: Engagement;
  }[];
  /** Largest first. */
  articles?: ReadArticle[];
  sources: {
    source: string;
    new: number;
    open: number;
    companies: number;
    facts_only: boolean;
  }[];
  text: MonthlyText;
}
