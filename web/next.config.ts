import type { NextConfig } from "next";

// Static export: the build writes plain files to out/, so the site needs no server and,
// as before, computes nothing at request time. Every number comes from data/site.json.
const config: NextConfig = {
  output: "export",
  trailingSlash: true,
  images: { unoptimized: true },
  poweredByHeader: false,
};

export default config;
