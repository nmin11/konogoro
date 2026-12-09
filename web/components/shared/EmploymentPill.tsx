import type { EmploymentType } from "@/lib/types";
import { EMPLOYMENT_LABEL } from "@/lib/labels";
import { Pill } from "./Pill";

/** Marks a posting that is not regular employment: 계약직, 업무위탁. */
export function EmploymentPill({ type }: { type: EmploymentType }) {
  if (type === "fulltime") return null;
  return <Pill tone="outline">{EMPLOYMENT_LABEL[type]}</Pill>;
}
