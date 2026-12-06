/** Sentences of the posting, in Japanese, that a stated value was read from. */
export function SourceQuote({
  label = "원문 표현",
  sentences,
}: {
  label?: string;
  sentences: string[];
}) {
  if (sentences.length === 0) return null;

  return (
    <div className="rounded-[10px] bg-wash px-3.5 py-2.5 text-sm text-muted">
      {label}
      {sentences.map((sentence) => (
        <span key={sentence} lang="ja" className="block whitespace-pre-line text-ink">
          「{sentence}」
        </span>
      ))}
    </div>
  );
}
