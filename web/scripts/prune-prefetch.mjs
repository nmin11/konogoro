// Drops the prefetch files of the job detail pages from the static export.
// Cloudflare Pages takes at most 20,000 files, and each job page comes with four.
// Links to job pages turn prefetch off, so these two are never requested;
// index.txt stays, as clicking a job reads it.
// If a link to a job page turns prefetch on, stop removing them.
import { readdirSync, rmSync } from "node:fs";
import { join } from "node:path";

const jobs = join(import.meta.dirname, "..", "out", "jobs");
let removed = 0;
for (const entry of readdirSync(jobs, { withFileTypes: true })) {
  if (!entry.isDirectory()) continue;
  const dir = join(jobs, entry.name);
  for (const file of readdirSync(dir)) {
    if (file.startsWith("__next.") && file.endsWith(".txt")) {
      rmSync(join(dir, file));
      removed += 1;
    }
  }
}
console.log(`pruned ${removed} prefetch files of job pages`);
