/**
 * scripts/build-sprites.mjs — regenerates public/sprites.svg
 *
 * public/sprites.svg is the SINGLE cached sprite file referenced by every
 * page's <use href="/website/sprites.svg#icon-*"> and
 * <use href="/website/sprites.svg#px-*"> elements. It is generated from the
 * two source-of-truth components:
 *   - src/components/icons.astro        (icon-* outline symbols)
 *   - src/components/pixel-sprites.astro (px-*  pixel-art symbols)
 *
 * PERF (2026-12-21 audit): these ~72KB of symbol definitions used to be
 * inlined into EVERY page's HTML (uncached, re-downloaded on every visit).
 * Now they live in ONE static file the browser caches forever.
 *
 * Run: node scripts/build-sprites.mjs   (or: bun scripts/build-sprites.mjs)
 */
import fs from 'node:fs';
import path from 'node:path';

const ROOT = path.resolve(new URL('..', import.meta.url).pathname);

function extractSymbols(file) {
  const src = fs.readFileSync(file, 'utf8');
  const start = src.indexOf('<svg');
  const end = src.lastIndexOf('</svg>');
  if (start === -1 || end === -1) throw new Error(`no svg root in ${file}`);
  let inner = src.slice(start, end);
  // strip the outer <svg ...> open tag
  inner = inner.slice(inner.indexOf('>') + 1);
  return inner.trim();
}

const icons = extractSymbols(path.join(ROOT, 'src/components/icons.astro'));
const pixels = extractSymbols(path.join(ROOT, 'src/components/pixel-sprites.astro'));

const out = `<!-- GENERATED FILE — do not edit by hand.
Source of truth: src/components/icons.astro + src/components/pixel-sprites.astro
Regenerate with: bun scripts/build-sprites.mjs -->
<svg xmlns="http://www.w3.org/2000/svg" width="0" height="0" style="position:absolute" aria-hidden="true">
${icons}
${pixels}
</svg>
`;

fs.writeFileSync(path.join(ROOT, 'public/sprites.svg'), out);
const kb = Math.round(Buffer.byteLength(out) / 1024);
console.log(`public/sprites.svg written — ${kb}KB`);
