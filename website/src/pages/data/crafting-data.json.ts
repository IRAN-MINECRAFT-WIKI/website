/**
 * /data/crafting-data.json — static endpoint (prerendered at build time).
 *
 * Serves the full crafting-page dataset (recipes for all 4 stations, item
 * index, icon fallbacks) as ONE cacheable static file instead of ~500KB of
 * inline JSON inside the crafting page's HTML. The browser caches it, so
 * repeat visits skip the download entirely (ETag/304 from GitHub Pages).
 */
import type { APIRoute } from 'astro';
import recipesJson from '@/data/crafting-recipes.json';
import allItems from '@/data/all-items.json';
import itemMobDrops from '@/data/item-mob-drops.json';
import fs from 'node:fs';
import path from 'node:path';

export const prerender = true;

const PUB = path.resolve('./public');

// Which items have a 3D .webp render (preferred over flat PNGs)
function listWebp(dir: string): Set<string> {
  if (!fs.existsSync(dir)) return new Set();
  return new Set(
    fs.readdirSync(dir).filter((f) => f.toLowerCase().endsWith('.webp'))
  );
}
const itemsRenderSet = [...listWebp(path.join(PUB, 'textures', 'items-render'))].map((f) =>
  f.replace(/\.webp$/, '')
);
const blocksRenderSet = [...listWebp(path.join(PUB, 'textures', 'blocks-render'))].map((f) =>
  f.replace(/\.webp$/, '')
);

// Which slugs live in /textures/blocks/ (client picks the right folder)
const blocksDir = path.join(PUB, 'textures', 'blocks');
const blockItems = fs.existsSync(blocksDir)
  ? fs.readdirSync(blocksDir).filter((f) => f.endsWith('.png')).map((f) => f.replace(/\.png$/, ''))
  : [];

export const GET: APIRoute = async () => {
  const payload = {
    // bump when the dataset changes so clients refresh their localStorage cache
    v: 4,
    recipes: recipesJson.recipes,
    itemIcons: (recipesJson as any).itemIcons || {},
    items: allItems,
    blockItems,
    renderItems: itemsRenderSet,
    renderBlocks: blocksRenderSet,
    itemMobDrops,
  };
  return new Response(JSON.stringify(payload), {
    headers: { 'Content-Type': 'application/json; charset=utf-8' },
  });
};
