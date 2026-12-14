import type { Metadata } from "next";
import { JobListView } from "@/components/job-list/JobListView";
import { listHeadlineStack, listOpenJobs } from "@/lib/data";
import { toListItem } from "@/lib/listing";

export const metadata: Metadata = { title: "공고" };

export default async function JobListPage() {
  // Only what the list needs is handed to the browser.
  const headline = await listHeadlineStack();
  return (
    <JobListView
      jobs={(await listOpenJobs()).map((job) => toListItem(job, headline))}
    />
  );
}
