import { redirect } from "next/navigation";

// The home of the canvas is the monthly report, which comes in W5.
// Until then the site opens on the list.
export default function HomePage() {
  redirect("/jobs/");
}
