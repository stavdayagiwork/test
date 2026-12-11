// Offline cache. Bump VERSION whenever a cached file changes.
const VERSION = 'pain-map-v3';
const ASSETS = [
  './', 'index.html', 'styles.css', 'manifest.webmanifest', 'icon.svg',
  'src/app.js', 'src/logic.js',
  'src/geometry/build.js', 'src/geometry/front.js', 'src/geometry/back.js', 'src/geometry/index.js',
  'src/data/catalog.js', 'src/data/referrals.js', 'src/data/actions.js',
  'src/ui/body.js', 'src/ui/sheet.js',
];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(VERSION).then((c) => c.addAll(ASSETS)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys()
    .then((keys) => Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

// Network first, cache fallback: data fixes reach users without a version bump.
self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET') return;
  e.respondWith(fetch(e.request)
    .then((res) => { const copy = res.clone(); caches.open(VERSION).then((c) => c.put(e.request, copy)); return res; })
    .catch(() => caches.match(e.request)));
});
