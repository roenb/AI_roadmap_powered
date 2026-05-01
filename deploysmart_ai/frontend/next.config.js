const { i18n } = require('./next-i18next.config');

/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  i18n, // [FIX] Registered i18n config so 'locale' is passed to getStaticProps
  async rewrites() {
    return [
      {
        source: '/api/proxy/ai_pod/:path*',
        destination: 'http://127.0.0.1:8000/api/v1/ai_pod/:path*',
      },
      {
        source: '/api/v1/:path*',
        destination: 'http://127.0.0.1:8000/api/v1/:path*',
      },
    ];
  },
  webpack: (config, { isServer }) => {
    if (!isServer) {
      config.resolve.fallback = {
        ...config.resolve.fallback,
        fs: false,
      };
    }
    return config;
  },
};

module.exports = nextConfig;