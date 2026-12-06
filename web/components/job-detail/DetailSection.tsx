import type { ReactNode } from "react";

/** A titled section of the posting body. */
export function DetailSection({
  title,
  children,
}: {
  title: string;
  children: ReactNode;
}) {
  return (
    <section className="flex flex-col gap-2.5">
      <h2 className="border-b-2 border-ink pb-2 text-xl font-bold tracking-[-0.02em]">
        {title}
      </h2>
      {children}
    </section>
  );
}
