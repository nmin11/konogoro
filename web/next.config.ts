import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Static export: every page is built from konogoro-data at build time.
  output: "export",
  trailingSlash: true,
  // No AGENTS.md: the note it would carry is in the repository's CLAUDE.md.
  agentRules: false,
  experimental: { agentUpgrade: false },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
