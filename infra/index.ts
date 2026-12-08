// Where the site is served: a Cloudflare Pages project and the domain in front of it.
// The pages themselves are uploaded by the daily workflow, not from here.
// Run by hand with `pulumi up`; needs CLOUDFLARE_API_TOKEN in the environment.

import * as cloudflare from "@pulumi/cloudflare";
import * as pulumi from "@pulumi/pulumi";

const DOMAIN = "konogoro.com";
const PROJECT = "konogoro";

const accountId = new pulumi.Config().require("accountId");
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

export const pagesAddress = project.subdomain;
