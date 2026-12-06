import type { ReactNode } from "react";
import { DetailSection } from "./DetailSection";

/**
 * Required or preferred requirements, one line per item of the original.
 * `children` follows the list: the quoted sentences behind a requirement.
 */
export function RequirementList({
  title,
  items,
  children,
}: {
  title: string;
  items: string[];
  children?: ReactNode;
}) {
  return (
    <DetailSection title={title}>
      <ul className="flex list-disc flex-col gap-2 pl-5">
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
      {children}
    </DetailSection>
  );
}
