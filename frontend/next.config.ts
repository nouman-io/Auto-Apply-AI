import type { NextConfig } from "next";
import { networkInterfaces } from "node:os";

const backendOrigin = (process.env.BACKEND_INTERNAL_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

const nextConfig: NextConfig = {
  allowedDevOrigins: ["localhost", "127.0.0.1", ...Object.values(networkInterfaces()).flatMap((addresses) =>
    (addresses || []).filter((entry) => entry.family === "IPv4" && !entry.internal).map((entry) => entry.address),
  )],
  async rewrites() {
    return [
      { source: "/api/:path*", destination: `${backendOrigin}/api/:path*` },
      { source: "/uploads/:path*", destination: `${backendOrigin}/uploads/:path*` },
    ];
  },
};

export default nextConfig;
