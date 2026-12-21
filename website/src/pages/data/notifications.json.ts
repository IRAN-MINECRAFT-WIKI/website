/**
 * /data/notifications.json — static endpoint (prerendered at build time).
 *
 * Serves the site-wide notification feed (authored in MineBed Studio →
 * datasets/notifications or the Rubika view's "اعلان سایت" composer).
 * The NotificationBanner component fetches this on every page load
 * (cache-busted) so publishes appear immediately for returning visitors.
 */
import type { APIRoute } from 'astro';
import notificationsJson from '@/data/notifications.json';

export const prerender = true;

export const GET: APIRoute = async () => {
  const payload = {
    v: 1,
    notifications: (notificationsJson as any).notifications ?? [],
  };
  return new Response(JSON.stringify(payload), {
    headers: { 'Content-Type': 'application/json; charset=utf-8' },
  });
};
