import type { Metadata } from "next";
import { JobListView } from "@/components/job-list/JobListView";
import { listOpenJobs } from "@/lib/data";
import { pageCount } from "@/lib/listing";

type Props = { params: Promise<{ page: string }> };

export const dynamicParams = false;

export async function generateStaticParams() {
  const pages = pageCount((await listOpenJobs()).length);
  const numbers = Array.from({ length: pages - 1 }, (_, i) => i + 2);
  return (numbers.length > 0 ? numbers : [1]).map((n) => ({ page: String(n) }));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return { title: `공고 ${(await params).page}페이지` };
}

export default async function JobListPageN({ params }: Props) {
  const page = Number((await params).page);
  return <JobListView jobs={await listOpenJobs()} page={page} />;
}
