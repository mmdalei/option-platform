/** @type {import('next').NextConfig} */
const backendOrigin = (process.env.OPTION_PLATFORM_API_ORIGIN ?? "http://127.0.0.1:8000").replace(/\/+$/, "");

const nextConfig = {
  reactStrictMode: true,
  allowedDevOrigins: ["*.e2b.app"],
  async rewrites() {
    return [
      { source: "/api/:path*", destination: `${backendOrigin}/api/:path*` },
      { source: "/ws/:path*", destination: `${backendOrigin}/ws/:path*` },
    ];
  },
};

export default nextConfig;
