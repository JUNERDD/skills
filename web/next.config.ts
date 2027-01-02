import type { NextConfig } from "next";
import createNextIntlPlugin from "next-intl/plugin";

const nextConfig: NextConfig = {
  async redirects() {
    return ["", "/zh-CN"].map((prefix) => ({
      source: `${prefix}/skills/:legacy(bugbot|thermobot)`,
      destination: `${prefix}/skills/code-doctor`,
      permanent: true,
    }));
  },
  experimental: {
    // 按需解析 barrel export，减小 motion 客户端包体
    optimizePackageImports: ["motion"],
  },
};

const withNextIntl = createNextIntlPlugin();

export default withNextIntl(nextConfig);
