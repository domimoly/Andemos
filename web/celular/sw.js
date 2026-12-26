const CAJA = 'andemos', ESPERA = 3000;  // con mala señal, a los 3 segundos se muestra la copia guardada

self.addEventListener('install', ev => {
  self.skipWaiting();
  ev.waitUntil(caches.open(CAJA).then(c => c.addAll(['./', 'calles.json', 'manifest.webmanifest', 'icono-192.png'])));
});
self.addEventListener('activate', ev => ev.waitUntil(self.clients.claim()));

async function responder(pedido) {
  const caja = await caches.open(CAJA), copia = await caja.match(pedido, { ignoreSearch: true });
  const nueva = fetch(pedido).then(r => {
    if (r.ok) caja.put(pedido, r.clone());
    return r;
  });
  if (!copia) return nueva;
  return Promise.race([nueva.catch(() => copia), new Promise(listo => setTimeout(listo, ESPERA, copia))]);
}

self.addEventListener('fetch', ev => {
  if (ev.request.method === 'GET' && ev.request.url.startsWith(self.registration.scope)) ev.respondWith(responder(ev.request));
});
