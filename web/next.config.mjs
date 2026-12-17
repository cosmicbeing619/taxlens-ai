// Next.js configuration for TaxLens AI.
// The Content-Security-Policy is the gateway guard from security-design.md:
// the only origin the page may contact besides itself is the configured API.

const apiBase = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";
// Next's dev server (hot reload / react-refresh) evaluates strings as code, so
// 'unsafe-eval' is required in development only - never in the production build.
const isDev = process.env.NODE_ENV !== "production";

const contentSecurityPolicy = [
  "default-src 'self'",
  // Next's inline bootstrap script needs 'unsafe-inline'; dev also needs eval.
  `script-src 'self' 'unsafe-inline'${isDev ? " 'unsafe-eval'" : ""}`,
  // Tailwind emits inline style attributes.
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data:",
  "font-src 'self' data:",
  `connect-src 'self' ${apiBase}`,
  "base-uri 'self'",
  "form-action 'self'",
  "frame-ancestors 'none'",
].join("; ");

/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  async headers() {
    return [
      {
        source: "/(.*)",
        headers: [
          { key: "Content-Security-Policy", value: contentSecurityPolicy },
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "no-referrer" },
        ],
      },
    ];
  },
};

export default nextConfig;
