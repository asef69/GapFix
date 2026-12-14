import type { NextConfig } from "next";

// cacheComponents / partialPrefetching (scaffold defaults) are intentionally off:
// GapFix pages are client-driven and a closed-book check must not keep
// hidden-route state alive across navigation.
const nextConfig: NextConfig = {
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
