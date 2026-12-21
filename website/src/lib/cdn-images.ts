/**
 * MineBed CDN image URLs — HuggingFace dataset (unlimited bandwidth).
 *
 * Repo: https://huggingface.co/datasets/Habib91700/minebed-assets
 * URL pattern: https://huggingface.co/datasets/Habib91700/minebed-assets/resolve/main/{dir}/{id}.png
 *
 * PERF (2026-12-21): removed the old ccvaults.com (mcicons) fallback —
 * that CDN has been dead (connection refused) for months, so any URL
 * built from it produced a guaranteed failed request + broken image.
 * All images now come from the HuggingFace dataset with local
 * `public/textures/*` PNG fallbacks in the pages.
 */

const HF_BASE = 'https://huggingface.co/datasets/Habib91700/minebed-assets/resolve/main';

// HuggingFace URL helpers

/**
 * Blocks known to be MISSING from the HuggingFace CDN (last verified
 * 2026-09-29). For these IDs, blockImgUrl() returns `null` so the
 * fallback chain in `wiki/blocks/[id].astro` + `wiki/blocks/index.astro`
 * serves the flat PNG from `public/textures/blocks/<name>.png`.
 *
 * These 14 IDs are "category" or "complex-model" blocks whose flat PNG
 * was never uploaded to the HF dataset:
 *   - banner, carpet, button, pressure-plate → variant categories
 *     (icon points to white/oak variant, copied into blocks/ locally).
 *   - item-frame, brewing-stand, hopper, repeater, comparator,
 *     tripwire-hook, redstone-wire, redstone-block, quartz-block,
 *     jack-o-lantern → downloaded from mcasset.cloud into blocks/.
 */
const KNOWN_MISSING_FROM_HF: ReadonlySet<string> = new Set([
  'banner',
  'brewing-stand',
  'button',
  'carpet',
  'comparator',
  'hopper',
  'item-frame',
  'jack-o-lantern',
  'pressure-plate',
  'quartz-block',
  'redstone-block',
  'redstone-wire',
  'repeater',
  'tripwire-hook',
]);

export function blockImgUrl(id: string): string | null {
  const kebab = id.replace(/^px-/, '').replace(/-face$/, '');
  // Skip HF for known-missing blocks — use local PNG fallback instead.
  if (KNOWN_MISSING_FROM_HF.has(kebab)) return null;
  return `${HF_BASE}/blocks/${kebab}.png`;
}

export function blockRenderUrl(id: string): string | null {
  const kebab = id.replace(/^px-/, '').replace(/-face$/, '');
  return `${HF_BASE}/blocks-render/${kebab}.png`;
}

export function mobImgUrl(id: string): string | null {
  const kebab = id.replace(/^px-/, '').replace(/-face$/, '');
  return `${HF_BASE}/mobs/${kebab}.png`;
}

export function mobRenderUrl(id: string): string | null {
  const kebab = id.replace(/^px-/, '').replace(/-face$/, '');
  return `${HF_BASE}/mobs-render/${kebab}.png`;
}

export function itemImgUrl(id: string): string | null {
  const kebab = id.replace(/^px-/, '').replace(/-face$/, '');
  return `${HF_BASE}/items/${kebab}.png`;
}

export function itemRenderUrl(id: string): string | null {
  const kebab = id.replace(/^px-/, '').replace(/-face$/, '');
  return `${HF_BASE}/items-render/${kebab}.png`;
}

export function uiImgUrl(id: string): string {
  return `${HF_BASE}/ui/${id}.png`;
}

export { HF_BASE };
