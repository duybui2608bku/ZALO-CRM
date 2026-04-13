import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  serverExternalPackages: ["sqlite", "sqlite3"],
};

export default nextConfig;
