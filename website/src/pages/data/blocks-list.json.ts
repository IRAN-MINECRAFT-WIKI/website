/**
 * /data/blocks-list.json — static endpoint (prerendered at build time).
 *
 * PERF (2026-12-21 audit fix): /wiki/blocks/ rendered ALL ~1000 block cards
 * into the HTML (~614KB). Now each category section ships its first 10 cards
 * and this cached JSON carries the rest — the client completes every section
 * after load, so the page looks identical while the HTML stays tiny.
 */
import type { APIRoute } from 'astro';
import { blocks, BLOCK_CATEGORIES } from '@/lib/data';
import { blockImgUrl } from '@/lib/cdn-images';
import fs from 'node:fs';
import path from 'node:path';

export const prerender = true;

const BASE = import.meta.env.BASE_URL;

// Same resolution chain as the page's blockImg() helper.
function blockImg(icon: string): string {
  const clean = icon.replace(/^px-/, '');
  const localPng = path.resolve('./public/textures/blocks', `${clean}.png`);
  if (fs.existsSync(localPng)) return `${BASE}textures/blocks/${clean}.png`;
  const localPngUnd = path.resolve('./public/textures/blocks', `${clean.replace(/-/g, '_')}.png`);
  if (fs.existsSync(localPngUnd)) return `${BASE}textures/blocks/${clean.replace(/-/g, '_')}.png`;
  const cdn = blockImgUrl(clean);
  if (cdn) return cdn;
  const renderPath = path.resolve('./public/textures/blocks-render', `${clean}.webp`);
  if (fs.existsSync(renderPath)) return `${BASE}textures/blocks-render/${clean}.webp`;
  return `${BASE}textures/blocks/${clean}.png`;
}

export const GET: APIRoute = async () => {
  const payload = {
    v: 1,
    categories: BLOCK_CATEGORIES.map((c) => ({ id: c.id, nameFa: c.nameFa, icon: c.icon })),
    blocks: blocks.map((b) => ({
      id: b.id,
      nameFa: b.nameFa,
      nameEn: b.nameEn,
      category: b.category,
      icon: b.icon,
      img: blockImg(b.icon),
    })),
  };
  return new Response(JSON.stringify(payload), {
    headers: { 'Content-Type': 'application/json; charset=utf-8' },
  });
};
