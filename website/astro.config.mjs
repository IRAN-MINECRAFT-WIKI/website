// @ts-check
import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';
import tailwind from '@astrojs/tailwind';
import mdx from '@astrojs/mdx';

// ⚙️ GitHub Pages project site (https://USER.github.io/website/)
// Hardcoded per project requirement — do NOT change.
const base = '/website/';

export default defineConfig({
  site: 'https://iran-minecraft-wiki.github.io/website',
  base: base,
  trailingSlash: 'ignore',
  output: 'static',
  build: {
    inlineStylesheets: 'auto',
    assets: '_assets',
  },
  redirects: {
    // Backwards-compat for old version URLs (pre Task 21 used unprefixed IDs).
    // Astro static output renders these as HTML meta-refresh stubs.
    // The base `/website/` prefix is required because this is a GitHub
    // Pages project site (astro.config `base`). Without it, the meta
    // refresh would 404 on the production URL.
    '/versions/1-21': '/website/versions/java-1-21',
    '/versions/1-20': '/website/versions/java-1-20',
    '/versions/1-19': '/website/versions/java-1-19',
    '/versions/1-18': '/website/versions/java-1-18',
    '/versions/1-17': '/website/versions/java-1-17',
    '/versions/1-16': '/website/versions/java-1-16',

    // /seeds/create was the old (v1) seed tool — retired; everything now
    // lives on the new Seed Finder at /seeds. Old links redirect there.
    '/seeds/create': '/website/seeds',

    // The seed-finder blog post is superseded by the live Seed Finder tool;
    // the article itself is kept untouched in the content collection, only
    // the route redirects readers to /seeds.
    '/blog/seed-finder-minebed': '/website/seeds',
  },
  integrations: [
    mdx(),
    tailwind({ applyBaseStyles: true }),
    sitemap({
      i18n: {
        defaultLocale: 'fa',
        locales: { fa: 'fa-IR', en: 'en-US' },
      },
      changefreq: 'weekly',
      priority: 0.8,
      // NOTE: do NOT set a global ``lastmod: new Date()`` — that would
      // tell Google every URL "changed today", which dilutes the value
      // of the lastmod signal.  When omitted, the sitemap integration
      // falls back to per-URL lastmod from the build's last-modified
      // time of each page's source file, which is what we want.

      // ⛔ Exclude URLs that cause Google Search Console errors:
      //  - admin panel (noindex + Disallow)
      //  - /authors/ pages (thin content, encoded URLs with spaces/&, Google flags them)
      //  - /tags/ pages (thin auto-generated tag pages)
      //  - /categories/ pages (thin auto-generated category pages)
      filter: (page) =>
        !page.includes('/admin-minebed-control') &&
        !page.includes('/authors/') &&
        !page.includes('/tags/') &&
        !page.includes('/categories/') &&
        !page.includes('/blog/seed-finder-minebed') &&
        !page.includes('/seeds/create'),
    }),
  ],
  image: {
    domains: ['cdn.imgurl.ir', 'huggingface.co', 'r2.mcpedl.com', 'media.forgecdn.net'],
  },
  compressHTML: true,
  experimental: {
    clientPrerender: true,
  },
  prefetch: {
    // PERF (2026-12-21): `prefetchAll + viewport` was downloading every
    // linked page (183KB each) as soon as it scrolled into view — dozens of
    // hidden MB on list pages like /wiki/blocks (343 links). Now links are
    // prefetched on hover/touch only, which is when the user actually
    // intends to navigate.
    prefetchAll: false,
    defaultStrategy: 'hover',
  },
});

