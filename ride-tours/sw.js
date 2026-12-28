// Keeps every file on the phone, so the ride works with no signal.
const NAME = 'ride-v1';
self.addEventListener('install', e => { self.skipWaiting(); });
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET' || !e.request.url.startsWith(self.registration.scope)) return;
  e.respondWith(caches.open(NAME).then(async c => {
    const hit = await c.match(e.request, { ignoreSearch: true });
    // page and lists: try for a fresh copy first, fall back to the saved one
    if (hit && /\.(mp3|woff2)$/.test(new URL(e.request.url).pathname)) return hit;
    try { return await fetch(e.request, { signal: AbortSignal.timeout(4000) }); } catch (x) { if (hit) return hit; throw x; }
  }));
});
