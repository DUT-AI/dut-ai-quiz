import { PHASE_DEVELOPMENT_SERVER } from 'next/constants.js';

/** @type {import('next').NextConfig} */
const nextConfig = {
  output: 'standalone',
  images: {
    remotePatterns: [
      {
        protocol: 'https',
        hostname: '**',
      },
      {
        protocol: 'http',
        hostname: '**',
      },
    ],
  },
  async rewrites() {
    return [
      {
        source: '/api/:path*',
        destination: `${process.env.INTERNAL_API_URL || 'http://localhost:8076'}/api/:path*`,
      },
    ];
  },
};

const configureNext = (phase) => ({
  ...nextConfig,
  // Keep local dev, browser tests, and production from rewriting each other's manifests.
  distDir: phase === PHASE_DEVELOPMENT_SERVER
    ? (process.env.PLAYWRIGHT_AUTH_TEST === '1' ? '.next-auth-tests' : '.next-dev')
    : '.next',
});

export default configureNext;
