/**
 * /data/gallery-blocks.json — static endpoint (prerendered at build time).
 *
 * PERF (2026-12-21 audit fix): the old /wiki/blocks/gallery page rendered
 * ALL ~1000 block cards into the HTML (1.4MB, 1002 <img> tags!) and merely
 * hid them client-side. Now the page ships only the first 24 cards in HTML
 * and the rest live here as one cacheable JSON file. The gallery fetches it
 * on demand (cache-busted like crafting-data) and renders each page of 24.
 */
import type { APIRoute } from 'astro';
import { blocks, BLOCK_CATEGORIES } from '@/lib/data';
import { blockRenderUrl, blockImgUrl } from '@/lib/cdn-images';
import fs from 'node:fs';
import path from 'node:path';

export const prerender = true;

export const GET: APIRoute = async () => {
  type CardEntry = {
    id: string;
    nameEn: string;
    nameFa: string;
    category: string;
    catName: string;
    catIcon: string;
    renderUrl: string | null;
    fallbackUrl: string;
  };

  const BASE = import.meta.env.BASE_URL;

  const cards: CardEntry[] = blocks.map((b) => {
    const clean = b.icon.replace(/^px-/, '').replace(/-face$/, '');
    const renderUrl = blockRenderUrl(clean);

    let fallbackUrl = blockImgUrl(clean) || '';
    if (!fallbackUrl) {
      const localRender = path.resolve('./public/textures/blocks-render', `${clean}.webp`);
      if (fs.existsSync(localRender)) {
        fallbackUrl = `${BASE}textures/blocks-render/${clean}.webp`;
      } else {
        fallbackUrl = `${BASE}textures/blocks/${clean}.png`;
      }
    }

    const cat = BLOCK_CATEGORIES.find((c) => c.id === b.category);
    return {
      id: b.id,
      nameEn: b.nameEn,
      nameFa: b.nameFa,
      category: b.category,
      catName: cat?.nameFa ?? b.category,
      catIcon: cat?.icon ?? '',
      renderUrl,
      fallbackUrl,
    };
  });

  // RESTYLE 2026-12-21: same meaningful ordering as the gallery page —
  // categories first (building, natural, ore, ...), 'other' last.
  const catOrder = new Map(BLOCK_CATEGORIES.map((c, i) => [c.id, i]));
  cards.sort(
    (a, b) =>
      (catOrder.get(a.category) ?? 99) - (catOrder.get(b.category) ?? 99) ||
      a.nameEn.localeCompare(b.nameEn)
  );

  const payload = {
    v: 1,
    total: cards.length,
    categories: BLOCK_CATEGORIES.map((c) => ({ id: c.id, nameFa: c.nameFa, icon: c.icon })),
    cards,
  };

  return new Response(JSON.stringify(payload), {
    headers: { 'Content-Type': 'application/json; charset=utf-8' },
  });
};
