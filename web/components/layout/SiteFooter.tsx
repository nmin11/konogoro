const CONTACT = "nmin1124@gmail.com";

export function SiteFooter() {
  return (
    <footer className="border-t border-rule">
      <div className="mx-auto flex max-w-280 flex-col gap-2 p-6 text-[13px] text-muted">
        <div className="flex flex-wrap justify-between gap-3">
          <span>このごろ · 한국 개발자를 위한 일본 채용 시장 리포트</span>
          {/* A plain link: the feed is a file, not a page of the app. */}
          <a href="/feed.xml" className="font-mono text-muted">
            RSS
          </a>
        </div>
        {/* Who answers for the site and how to reach them: sources ask for it,
            and corrections and removals are requested here. */}
        <p>
          개인이 운영하는 사이트이며, 실린 정보의 책임은 운영자에게 있습니다.
          문의와 정정·삭제 요청:{" "}
          <a href={`mailto:${CONTACT}`} className="font-mono text-muted">
            {CONTACT}
          </a>
        </p>
      </div>
    </footer>
  );
}
