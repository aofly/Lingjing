import tailwindcss from '@tailwindcss/vite'
import catalog from './generated/routes.json' with { type: 'json' }

const base = 'https://ai.xingaofei.com'
const routes = [
  '/',
  '/industry',
  '/compute',
  '/hardware',
  '/impact',
  '/models',
  '/rankings',
  '/usage',
  '/compare',
  '/timeline',
  '/about',
  ...catalog.map((id) => '/model/' + id),
]

export default defineNuxtConfig({
  compatibilityDate: '2026-01-01',
  devtools: { enabled: false },
  css: ['~/assets/main.css', '~/assets/discovery.css'],
  vite: { plugins: [tailwindcss()] },
  runtimeConfig: { public: { base, production: process.env.VERCEL_ENV === 'production' } },
  app: {
    head: {
      htmlAttrs: { lang: 'zh-CN' },
      link: [{ rel: 'icon', href: '/brand.svg', type: 'image/svg+xml' }],
      meta: [{ name: 'theme-color', content: '#285bff' }],
    },
  },
  nitro: {
    publicAssets: [{ dir: '../generated/public', baseURL: '/' }],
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
