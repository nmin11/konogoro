export function SourceLink({ url }: { url: string }) {
  return (
    <a
      href={url}
      target="_blank"
      rel="noreferrer"
      className="rounded-full border border-control px-5 py-3 text-center font-medium no-underline"
    >
      원문 보기 ↗
    </a>
  );
}
