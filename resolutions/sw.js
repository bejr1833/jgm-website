// Network first, so updates arrive at once; the saved copy is used when offline.
const CACHE = 'resolved-1';
const FILES = ['/', '/style.css', '/data.js', '/app.js', '/manifest.webmanifest', '/icons/icon.svg', '/icons/icon-192.png',
  '/fonts/libre-caslon-text-latin-400-normal.woff2', '/fonts/alegreya-sans-latin-400-normal.woff2', '/fonts/alegreya-sans-latin-700-normal.woff2'];
self.addEventListener('install', e => e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(k => Promise.all(k.filter(x => x !== CACHE).map(x => caches.delete(x)))).then(() => self.clients.claim())));
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET' || new URL(e.request.url).origin !== location.origin) return;
  e.respondWith(fetch(e.request).then(r => {
    if (r.ok && !r.redirected) { const copy = r.clone(); e.waitUntil(caches.open(CACHE).then(c => c.put(e.request, copy))); }
    return r;
  }).catch(() => caches.match(e.request, {ignoreSearch:true}).then(r => r || (e.request.mode === 'navigate' ? caches.match('/') : Response.error()))));
});
