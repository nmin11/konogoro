import type { NotableChange } from "@/lib/types";
import { notableText } from "@/lib/report";

export function NotableChanges({ changes }: { changes: NotableChange[] }) {
  if (changes.length === 0) {
    return <p className="text-body">특별한 변화가 없었습니다.</p>;
  }
  return (
    <ul className="flex list-disc flex-col gap-1.5 pl-4.5">
      {changes.map((change) => {
        const text = notableText(change);
        return <li key={text}>{text}</li>;
      })}
    </ul>
  );
}
