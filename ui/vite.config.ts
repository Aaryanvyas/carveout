import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'

// The build goes straight into the Python package, which serves it (`carveout ui`).
// The built files are committed, so pip/uv users never need Node.
export default defineConfig({
  base: '/',
  plugins: [vue(), tailwindcss()],
  build: {
    outDir: fileURLToPath(new URL('../src/carveout/ui/static', import.meta.url)),
    emptyOutDir: true,
    // No inline <script>/<style>: the server's CSP is script-src 'self'; style-src 'self'.
    assetsInlineLimit: 0,
    modulePreload: { polyfill: false },
    reportCompressedSize: false,
  },
  server: {
    // `npm run dev` with `uv run carveout ui --no-browser` running on the default port.
    proxy: { '/api': 'http://127.0.0.1:8765' },
  },
})
