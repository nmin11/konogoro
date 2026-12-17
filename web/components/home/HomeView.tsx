import type { JobSummary, MonthlyReport, WeeklyReport } from "@/lib/types";
import { MonthlyHero } from "./MonthlyHero";
import { MonthlyStack } from "./MonthlyStack";
import { MonthlySummary } from "./MonthlySummary";
import { WeeklyNews } from "./WeeklyNews";

/** The home once a monthly report is out: the month leads, the week follows. */
export function HomeView({
  monthly,
  weekly,
  jobs,
}: {
  monthly: MonthlyReport;
  weekly?: WeeklyReport;
  jobs: JobSummary[];
}) {
  return (
    <>
      <MonthlyHero report={monthly} />
      <section className="border-y border-line bg-wash">
        <div className="mx-auto flex max-w-280 flex-wrap gap-14 px-6 py-14">
          <MonthlyStack report={monthly} />
          <MonthlySummary report={monthly} />
        </div>
      </section>
      {weekly && <WeeklyNews report={weekly} jobs={jobs} />}
    </>
  );
}
