import { randomBytes } from 'node:crypto'
import { fileURLToPath } from 'node:url'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig(({ command, mode }) => {
  const demo = mode === 'demo'
  const demoApi = 'http://127.0.0.1:8001'
  const config = {
    plugins: [react()],
    ...(demo && {
      define: { 'import.meta.env.VITE_API_URL': JSON.stringify(demoApi) },
    }),
  }
  if (command !== 'serve') return config

  const nonce = randomBytes(24).toString('base64')
  const api = new URL(demo ? demoApi : process.env.VITE_API_URL || 'http://127.0.0.1:8000')
  if (!['http:', 'https:'].includes(api.protocol)) throw new Error('Invalid Vite API protocol')
  const port = demo ? 5174 : 5173
  return {
    ...config,
    html: { cspNonce: nonce },
    server: {
      fs: {
        allow: [fileURLToPath(new URL('.', import.meta.url))],
        deny: ['.env', '.env.*', '*.{crt,pem,key,bak,mdf,ldf}', '**/.git/**', '**/uploads/**'],
      },
      ...(demo && { host: '127.0.0.1', port, strictPort: true }),
      headers: {
        'X-Content-Type-Options': 'nosniff',
        'X-Frame-Options': 'DENY',
        'Referrer-Policy': 'no-referrer',
        'Permissions-Policy': 'camera=(), microphone=(), geolocation=()',
        'Content-Security-Policy': [
          "default-src 'self'",
          `script-src 'self' 'nonce-${nonce}'`,
          "style-src 'self' 'unsafe-inline'",
          "img-src 'self' data: blob:",
          `connect-src 'self' ${api.origin} ws://localhost:${port} ws://127.0.0.1:${port}`,
          "frame-src 'self' blob:",
          "frame-ancestors 'none'",
          "object-src 'none'",
          "base-uri 'self'",
          "form-action 'self'",
        ].join('; '),
      },
    },
  }
})
