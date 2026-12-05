const development = process.env.NODE_ENV === 'development'
export default {
  ...(development ? {
    async rewrites() {
      return [
        { source: '/api/:path*', destination: 'http://127.0.0.1:8000/api/:path*' },
        { source: '/about', destination: '/' },
        { source: '/working', destination: '/' },
        { source: '/projects', destination: '/' },
        { source: '/projects/:path*', destination: '/' },
        { source: '/field', destination: '/' },
        { source: '/field/:path*', destination: '/' },
      ]
    },
  } : { output: 'export' }),
}
