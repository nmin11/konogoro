import type { Metadata } from "next";
import { JobListView } from "@/components/job-list/JobListView";
import { listOpenJobs } from "@/lib/data";

export const metadata: Metadata = { title: "공고" };

export default async function JobListPage() {
  return <JobListView jobs={await listOpenJobs()} page={1} />;
}
