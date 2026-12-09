// Where the site is served: a Cloudflare Pages project and the domain in front of it.
// The pages themselves are uploaded by the daily workflow, not from here.
// A small Worker starts that workflow every morning.
// Run by hand with `pulumi up`; needs CLOUDFLARE_API_TOKEN in the environment.

import { readFileSync } from "node:fs";
import { join } from "node:path";
import * as cloudflare from "@pulumi/cloudflare";
import * as pulumi from "@pulumi/pulumi";

const DOMAIN = "konogoro.com";
const PROJECT = "konogoro";

const config = new pulumi.Config();
const accountId = config.require("accountId");
const zone = cloudflare.getZoneOutput({ filter: { name: DOMAIN } });

const project = new cloudflare.PagesProject("site", {
  accountId,
  name: PROJECT,
  // Uploads to this branch are the live site; any other branch is a preview.
  productionBranch: "main",
});

new cloudflare.PagesDomain("domain", {
  accountId,
  projectName: project.name,
  name: DOMAIN,
});

// The apex cannot hold a real CNAME; Cloudflare flattens a proxied one.
new cloudflare.DnsRecord("apex", {
  zoneId: zone.zoneId,
  name: DOMAIN,
  type: "CNAME",
  content: project.subdomain,
  proxied: true,
  ttl: 1, // automatic, required when proxied
});

// www has no site of its own.
// The record only brings requests to Cloudflare (100:: is the address for "no origin"),
// where the rule below sends them to the apex.
new cloudflare.DnsRecord("www", {
  zoneId: zone.zoneId,
  name: `www.${DOMAIN}`,
  type: "AAAA",
  content: "100::",
  proxied: true,
  ttl: 1,
});

new cloudflare.Ruleset("redirects", {
  zoneId: zone.zoneId,
  name: "redirects",
  kind: "zone",
  phase: "http_request_dynamic_redirect",
  rules: [
    {
      description: "www to apex",
      expression: `(http.host eq "www.${DOMAIN}")`,
      action: "redirect",
      actionParameters: {
        fromValue: {
          statusCode: 301,
          targetUrl: { expression: `concat("https://${DOMAIN}", http.request.uri.path)` },
          preserveQueryString: true,
        },
      },
    },
  ],
});

// GitHub token that may start workflows of this repository and nothing else.
const wake = new cloudflare.WorkersScript("wake", {
  accountId,
  scriptName: "konogoro-wake",
  mainModule: "wake.js",
  content: readFileSync(join(__dirname, "wake.js"), "utf8"),
  compatibilityDate: "2026-12-01",
  bindings: [
    { type: "secret_text", name: "GITHUB_TOKEN", text: config.requireSecret("githubToken") },
  ],
  observability: { enabled: true },
});

new cloudflare.WorkersCronTrigger("wake-schedule", {
  accountId,
  scriptName: wake.scriptName,
  schedules: [{ cron: "30 21 * * *" }], // UTC; 06:30 in Japan
});

export const pagesAddress = project.subdomain;
