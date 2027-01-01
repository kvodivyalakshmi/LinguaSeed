import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { loadEnv, type Plugin } from 'vite'
import { defineConfig } from 'vitest/config'

function publicDemo(production: boolean): Plugin {
  const zip = readFileSync(new URL('../language-packs/fictional-meadow.zip', import.meta.url))
  const digest = createHash('sha256').update(zip).digest('hex')
  if (digest !== 'a34979bc7b2314f7e7f11fadc9febb1aabf1d9a9bb958149b1f847598c7ec619') {
    throw new Error('Review the fictional pack and regenerate the demo fixture before publishing.')
  }
  const fileName = 'fictional-meadow.zip'
  return {
    name: 'linguaseed-demo',
    transformIndexHtml: {
      order: 'pre',
      handler(html) {
        return html.replace('/src/main.tsx', '/src/demo/main.tsx')
          .replace('<head>', production ? `<head>
  <meta http-equiv="Content-Security-Policy" content="default-src 'self'; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'">
  <meta name="referrer" content="no-referrer">` : '<head>')
      },
    },
    generateBundle() {
      this.emitFile({ type: 'asset', fileName, source: zip })
    },
    configureServer(server) {
      server.middlewares.use('/' + fileName, (_, response) => {
        response.setHeader('Content-Type', 'application/zip')
        response.end(zip)
      })
    },
  }
}

export default defineConfig(({ mode, command }) => {
  const demo = loadEnv(mode, process.cwd(), 'VITE_DEMO_MODE').VITE_DEMO_MODE === 'true'
  const hosted = mode === 'hosted'
  if (hosted && demo) throw new Error('The hosted application requires VITE_DEMO_MODE=false.')
  if (mode === 'demo' && !demo) throw new Error('Set VITE_DEMO_MODE=true for the public build.')
  return {
    plugins: [react(), tailwindcss(), ...(demo ? [publicDemo(command === 'build')] : [])],
    envPrefix: demo || hosted ? [] : 'VITE_',
    define: { 'import.meta.env.VITE_HOSTED': JSON.stringify(hosted) },
    build: { outDir: demo ? 'dist-demo' : 'dist' },
    test: { environment: 'jsdom', include: ['tests/**/*.test.tsx'] },
  }
})
