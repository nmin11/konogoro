// Starts the daily workflow on GitHub at the scheduled minute.
// GitHub's own schedule ran five to ten hours late; this only replaces the alarm clock,
// collecting and deploying still happen in the workflow.

const DISPATCH = "https://api.github.com/repos/nmin11/konogoro/actions/workflows/daily.yml/dispatches";

export default {
  async scheduled(controller, env) {
    const response = await fetch(DISPATCH, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${env.GITHUB_TOKEN}`,
        Accept: "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "konogoro-wake",
      },
      body: JSON.stringify({ ref: "main" }),
    });
    // Thrown errors show up as failed invocations in the Worker's logs.
    if (!response.ok) {
      throw new Error(`GitHub answered ${response.status}: ${await response.text()}`);
    }
  },
};
