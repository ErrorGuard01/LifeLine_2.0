// LifeLine Offline Service Worker (sw.js) v2
// NEVER caches live /api/* or /ws requests under Cache-First.
const CACHE_NAME = 'lifeline-offline-v2';
const CORE_LOCAL_ASSETS = [
  '/',
  '/static/index.html',
  '/static/app.js',
  '/static/styles.css',
  '/static/track.html',
  '/static/track.js',
];
const OPTIONAL_CDN_ASSETS = [
  'https://cdn.tailwindcss.com',
  'https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css',
  'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css',
  'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js',
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then(async (cache) => {
      // Cache each asset independently so a single offline CDN URL never fails SW install
      await Promise.allSettled(
        [...CORE_LOCAL_ASSETS, ...OPTIONAL_CDN_ASSETS].map((url) =>
          cache.add(url).catch(() => null)
        )
      );
    })
  );
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener('fetch', (event) => {
  if (event.request.method !== 'GET') return;

  const url = new URL(event.request.url);

  // Never cache WebSocket or live API responses under Cache-First
  if (url.pathname.startsWith('/api/') || url.pathname === '/ws' || url.pathname === '/health') {
    event.respondWith(
      fetch(event.request).catch(() =>
        new Response(JSON.stringify({ offline: true, message: 'Network unavailable.' }), {
          status: 503,
          headers: { 'Content-Type': 'application/json' },
        })
      )
    );
    return;
  }

  // Only cache same-origin static assets & known libraries; skip dynamic uploads/tiles
  const isTile = url.hostname.includes('openstreetmap.org');
  const isUpload = url.pathname.startsWith('/uploads/') || url.pathname.startsWith('/static/uploads/');
  if (isTile || isUpload) return;

  // Cache-First with network update for static shell assets
  event.respondWith(
    caches.match(event.request).then((cachedResponse) => {
      const networkFetch = fetch(event.request)
        .then((networkResponse) => {
          if (networkResponse && networkResponse.status === 200) {
            const clone = networkResponse.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(event.request, clone));
          }
          return networkResponse;
        })
        .catch(() => {
          if (cachedResponse) return cachedResponse;
          const accept = event.request.headers.get('accept') || '';
          if (accept.includes('text/html')) return caches.match('/static/index.html');
          return undefined;
        });
      return cachedResponse || networkFetch;
    })
  );
});
