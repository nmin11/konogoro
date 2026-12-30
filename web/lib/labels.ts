import type {
  Benefit,
  EmploymentType,
  Engagement,
  EnglishLevel,
  JapaneseLevel,
  Level,
  Remote,
  RetirementPay,
  Role,
  Screening,
  VisaSupport,
  YesNoUnknown,
} from "./types";
import type { RoleFilter } from "./filters";

/** Shown wherever a posting does not state a value. */
export const NOT_STATED = "공고에 없음";

export const LEVEL_LABEL: Record<Level, string> = {
  junior: "주니어",
  mid: "미들",
  senior: "시니어",
  lead: "리드",
};

export const ROLE_LABEL: Record<Role, string> = {
  backend: "백엔드",
  frontend: "프론트엔드",
  fullstack: "풀스택",
  mobile: "모바일",
  game_client: "게임 클라이언트",
  game_server: "게임 서버",
  game_other: "게임 기타",
  embedded: "임베디드",
  infra: "인프라 · SRE",
  security: "보안",
  data: "데이터",
  ai: "AI · ML",
  qa: "QA",
  cre: "CRE",
  fde: "FDE",
  corporate_it: "사내 IT",
  erp: "ERP · 업무 패키지",
  manager: "매니저",
  pm: "PM",
  open: "오픈 포지션",
  other: "기타",
  not_engineering: "비개발",
};

/** The role choices of the list filter, which the weekly report counts by too. */
export const ROLE_FILTER_LABEL: Record<RoleFilter, string> = {
  backend: ROLE_LABEL.backend,
  frontend: ROLE_LABEL.frontend,
  mobile: ROLE_LABEL.mobile,
  infra: ROLE_LABEL.infra,
  data: ROLE_LABEL.data,
  ai: ROLE_LABEL.ai,
  game: "게임",
};

export const JAPANESE_LABEL: Record<JapaneseLevel, string> = {
  none: "불문",
  conversational: "일상 회화",
  business: "비즈니스",
  fluent: "네이티브 수준",
  unknown: NOT_STATED,
};

export const ENGLISH_LABEL: Record<EnglishLevel, string> = {
  none: "불문",
  basic: "기초",
  business: "비즈니스",
  unknown: NOT_STATED,
};

export const REMOTE_LABEL: Record<Remote, string> = {
  none: "출근",
  partial: "원격 병행",
  full: "원격 가능",
  unknown: NOT_STATED,
};

export const EMPLOYMENT_LABEL: Record<EmploymentType, string> = {
  fulltime: "정사원",
  contract: "계약직",
  outsourcing: "업무 위탁",
  other: "기타",
};

export const ENGAGEMENT_LABEL: Record<Engagement, string> = {
  in_house: "자사 서비스",
  contracted: "수탁 개발",
  onsite: "고객사 상주",
  unknown: NOT_STATED,
};

export const OVERSEAS_LABEL: Record<YesNoUnknown, string> = {
  yes: "가능",
  no: "일본 거주자만",
  unknown: NOT_STATED,
};

export const VISA_LABEL: Record<VisaSupport, string> = {
  yes: "명시함",
  conditional: "조건부",
  no: "지원하지 않음",
  unknown: NOT_STATED,
};

export const SCREENING_LABEL: Record<Screening, string> = {
  yes: "있음",
  conditional: "경우에 따라 있음",
  not_listed: "전형 절차에 없음",
  no: "없음",
  unknown: NOT_STATED,
};

export const BENEFIT_LABEL: Record<Benefit, string> = {
  relocation: "이주 지원",
  language: "어학 지원",
  housing: "주택 수당",
  equipment: "장비 지원",
  learning: "학습 지원",
  health: "건강 지원",
  remote_allowance: "재택 수당",
  stock: "주식 보상",
  side_job: "부업 허용",
  flextime: "플렉스 타임",
  childcare: "육아 지원",
  pension: "확정거출연금",
  meal: "식사 지원",
  stock_purchase: "종업원 지주회",
};

/** These two matter most to someone applying from Korea, so they lead. */
export const LEADING_BENEFITS: readonly Benefit[] = ["relocation", "language"];

const PREFECTURE_LABEL: Record<string, string> = {
  東京都: "도쿄",
  大阪府: "오사카",
  京都府: "교토",
  福岡県: "후쿠오카",
  愛知県: "아이치",
  神奈川県: "가나가와",
  千葉県: "지바",
  埼玉県: "사이타마",
  北海道: "홋카이도",
  宮城県: "미야기",
  兵庫県: "효고",
  広島県: "히로시마",
  島根県: "시마네",
  沖縄県: "오키나와",
};

/** Prefectures without a Korean label stay in Japanese. */
export function locationLabel(prefecture: string): string {
  return PREFECTURE_LABEL[prefecture] ?? prefecture;
}

export const RETIREMENT_LABEL: Record<RetirementPay, string> = {
  yes: "있음",
  pension_only: "연금 제도만",
  no: "없음",
  unknown: NOT_STATED,
};
