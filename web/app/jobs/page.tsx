import type { Metadata } from "next";
import { JobListView } from "@/components/job-list/JobListView";
import { listOpenJobs } from "@/lib/data";
import { toListItem } from "@/lib/listing";

export const metadata: Metadata = { title: "공고" };

export default async function JobListPage() {
  // Only what the list needs is handed to the browser.
  return <JobListView jobs={(await listOpenJobs()).map(toListItem)} />;
}
