import { listWeeklyReports } from "@/lib/data";
import { SITE_URL, formatWeek, weeklyPath, weeklySummary } from "@/lib/report";

// Written once at build time, as out/feed.xml.
export const dynamic = "force-static";

const escapeXml = (text: string) =>
  text.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");

/** A report comes out the morning after its week ends, Japan time. */
function publishedAt(end: string): string {
  const date = new Date(`${end}T00:00:00+09:00`);
  date.setUTCDate(date.getUTCDate() + 1);
  return date.toUTCString();
}

export async function GET() {
  const reports = await listWeeklyReports();
  const items = reports.map((report) => {
    const url = SITE_URL + weeklyPath(report);
    return `    <item>
      <title>${escapeXml(`주간 소식 · ${formatWeek(report)}`)}</title>
      <link>${url}</link>
      <guid>${url}</guid>
      <pubDate>${publishedAt(report.end)}</pubDate>
      <description>${escapeXml(weeklySummary(report))}</description>
    </item>`;
  });
  const feed = `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>このごろ</title>
    <link>${SITE_URL}/</link>
    <description>한국 개발자를 위한 일본 채용 시장 리포트</description>
    <language>ko</language>
${items.join("\n")}
  </channel>
</rss>
`;
  return new Response(feed, {
    headers: { "Content-Type": "application/rss+xml; charset=utf-8" },
  });
}
