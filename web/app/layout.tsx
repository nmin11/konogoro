import type { Metadata } from "next";
import { IBM_Plex_Mono, Noto_Sans_KR } from "next/font/google";
import type { ReactNode } from "react";
import "./globals.css";
import { SiteFooter } from "@/components/layout/SiteFooter";
import { SiteHeader } from "@/components/layout/SiteHeader";
import { listMonthlyReports } from "@/lib/data";
import { monthlyPath } from "@/lib/monthly";
import { THEME_SCRIPT } from "@/lib/theme";

const notoSansKr = Noto_Sans_KR({
  weight: ["400", "500", "700"],
  variable: "--font-noto-sans-kr",
  preload: false,
});

const plexMono = IBM_Plex_Mono({
  weight: ["400", "500"],
  subsets: ["latin"],
  variable: "--font-plex-mono",
});

export const metadata: Metadata = {
  metadataBase: new URL("https://konogoro.com"),
  title: {
    default: "このごろ: 한국 개발자를 위한 일본 채용 시장 리포트",
    template: "%s | このごろ",
  },
  alternates: {
    types: { "application/rss+xml": "/feed.xml" },
  },
  description:
    "일본 기업의 개발자 채용 공고를 한국어로 옮겨 정리합니다. 각 공고에서 원문으로 이동할 수 있습니다.",
};

export default async function RootLayout({ children }: { children: ReactNode }) {
  const [monthly] = await listMonthlyReports();
  return (
    <html
      lang="ko"
      className={`${notoSansKr.variable} ${plexMono.variable} h-full antialiased`}
      suppressHydrationWarning
    >
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_SCRIPT }} />
      </head>
      <body className="flex min-h-full flex-col text-[15px] leading-[1.6]">
        <SiteHeader reportHref={monthly && monthlyPath(monthly)} />
        <main className="flex-auto">{children}</main>
        <SiteFooter />
      </body>
    </html>
  );
}
