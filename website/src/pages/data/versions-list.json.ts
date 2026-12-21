/**
 * /data/versions-list.json — static endpoint (prerendered at build time).
 *
 * PERF (2026-12-21 audit fix): /versions/ rendered ALL ~83 version cards
 * into the HTML (~383KB). Now each section ships its first 8 cards and the
 * rest stream in from this cached file; the client renders pages of 8 per
 * platform and runs the search over this data.
 */
import type { APIRoute } from 'astro';
import { javaVersions, bedrockVersions } from '@/lib/data';

export const prerender = true;

type V = (typeof javaVersions)[number];

function compact(v: V) {
  return {
    id: v.id,
    nameFa: v.nameFa,
    version: v.version || '',
    codename: v.codename || '',
    summary: v.summary || '',
    releaseDate: v.releaseDate || '',
    icon: v.icon || 'px-grass-block',
    isLatest: !!v.isLatest,
    featured: !!v.featured,
  };
}

export const GET: APIRoute = async () => {
  const payload = {
    v: 1,
    java: javaVersions.map(compact),
    bedrock: bedrockVersions.map(compact),
  };
  return new Response(JSON.stringify(payload), {
    headers: { 'Content-Type': 'application/json; charset=utf-8' },
  });
};
