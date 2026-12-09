export function SiteFooter() {
  return (
    <footer className="border-t border-rule">
      <div className="mx-auto flex max-w-280 flex-wrap justify-between gap-3 p-6 text-[13px] text-muted">
        <span>このごろ · 한국 개발자를 위한 일본 채용 시장 리포트</span>
        {/* A plain link: the feed is a file, not a page of the app. */}
        <a href="/feed.xml" className="font-mono text-muted">
          RSS
        </a>
      </div>
    </footer>
  );
}
