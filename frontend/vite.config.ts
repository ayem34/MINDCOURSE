import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'
import { VitePWA } from 'vite-plugin-pwa'

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    // Application installable sur le téléphone, qui s'ouvre même sans réseau.
    VitePWA({
      registerType: 'autoUpdate',
      includeAssets: ['favicon.svg'],
      manifest: {
        name: 'MindCourse',
        short_name: 'MindCourse',
        description: 'Enregistre tes cours, reçois des notes rédigées et pose tes questions.',
        lang: 'fr',
        start_url: '/',
        display: 'standalone',
        background_color: '#f8fafc',
        theme_color: '#3730a3',
        icons: [
          { src: '/icon-192.png', sizes: '192x192', type: 'image/png' },
          { src: '/icon-512.png', sizes: '512x512', type: 'image/png' },
          { src: '/icon-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
        ],
      },
      workbox: {
        navigateFallback: '/index.html',
        // Les appels à l'API ne sont jamais mis en cache par le service worker.
        navigateFallbackDenylist: [/^\/api\//],
      },
    }),
  ],
  server: {
    // En développement, les appels à /api sont redirigés vers le backend FastAPI.
    // Le navigateur ne voit qu'une seule adresse : pas de problème de CORS.
    proxy: {
      '/api': 'http://localhost:8000',
    },
  },
})
