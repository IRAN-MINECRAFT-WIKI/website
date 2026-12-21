/**
 * /data/mods-list.json — static endpoint (prerendered at build time).
 *
 * PERF (2026-12-21 audit fix): /mods/ used to render ALL mods (ModCard
 * markup + images + meta) into the HTML (~394KB). Now the page ships the
 * first 12 cards and this file carries the REST as compact JSON — the
 * client renders later pages, and search/sort run over this data instead
 * of parsing hundreds of DOM nodes.
 */
import type { APIRoute } from 'astro';
import { mods, categories } from '@/lib/data';

export const prerender = true;

// The exact same normalized search blob ModCard.astro builds, so client-side
// search behaves identically to the old DOM-scraping filter.
function buildSearch(m: (typeof mods)[number]): string {
  const parts: string[] = [
    m.name,
    m.nameFa,
    m.persianName,
    m.keywords,
    m.tagline,
    m.desc,
    m.catName,
    m.size,
    m.version,
    m.author,
    Array.isArray(m.seoKeywords) ? m.seoKeywords.join(' ') : m.seoKeywords,
  ].filter((s): s is string => Boolean(s && typeof s === 'string'));
  return parts.join(' ').toLowerCase();
}

export const GET: APIRoute = async () => {
  const payload = {
    v: 1,
    total: mods.length,
    categories: categories.map((c) => ({ id: c.id, name: c.name })),
    mods: mods.map((m) => ({
      id: m.id,
      name: m.name,
      nameFa: m.nameFa || m.name,
      tagline: m.tagline || '',
      cover: m.cover || null,
      category: m.category,
      catName: m.catName || m.category,
      version: m.version || '',
      size: m.size || '',
      isNew: !!m.isNew,
      featured: !!m.featured,
      keywords: m.keywords || '',
      search: buildSearch(m),
    })),
  };

  return new Response(JSON.stringify(payload), {
    headers: { 'Content-Type': 'application/json; charset=utf-8' },
  });
};
