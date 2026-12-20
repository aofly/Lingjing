import tailwindcss from '@tailwindcss/vite'
import catalog from './data/export/models.json' with { type: 'json' }

const base = 'https://ai.xingaofei.com'
const routes = [
  '/',
  '/models',
  '/rankings',
  '/compare',
  '/timeline',
  '/about',
  ...catalog.models.map((m) => '/model/' + m.id.replace('/', '--')),
]

export default defineNuxtConfig({
  compatibilityDate: '2026-01-01',
  devtools: { enabled: false },
  css: ['~/assets/main.css', '~/assets/discovery.css', '~/assets/panorama.css'],
  vite: { plugins: [tailwindcss()] },
  runtimeConfig: { public: { base } },
  app: {
    head: {
      htmlAttrs: { lang: 'zh-CN' },
      link: [{ rel: 'icon', href: '/brand.svg', type: 'image/svg+xml' }],
      meta: [{ name: 'theme-color', content: '#285bff' }],
    },
  },
  nitro: {
    publicAssets: [{ dir: '../data/export', baseURL: '/' }],
    prerender: { routes, crawlLinks: false, concurrency: 6, failOnError: true },
  },
  hooks: {
    'nitro:build:public-assets': async (nitro) => {
      const { writeFile } = await import('node:fs/promises')
      const root = nitro.options.output.publicDir
      const sitemap = routes.map((r) => '<url><loc>' + base + r + '</loc></url>').join('\n')
      await writeFile(
        root + '/sitemap.xml',
        '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' +
          sitemap +
          '</urlset>',
      )
      await writeFile(
        root + '/robots.txt',
        'User-agent: *\nAllow: /\nSitemap: ' + base + '/sitemap.xml\n',
      )
    },
  },
})
