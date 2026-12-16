import type { NextConfig } from "next";

// cacheComponents / partialPrefetching (scaffold defaults) are intentionally off:
// GapFix pages are client-driven and a closed-book check must not keep
// hidden-route state alive across navigation.
const nextConfig: NextConfig = {
  // Self-contained server bundle for the Docker image (deploy/frontend.Dockerfile).
  // No effect on `npm run dev`.
  output: "standalone",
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
