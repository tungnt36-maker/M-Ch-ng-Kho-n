// Lưu sổ tay để xem offline. Có mạng: lấy bản mới nhất; mất mạng: mở bản đã lưu.
const KHO = "so-tay-ma-v2";
const GOC = ["./", "./index.html", "./manifest.webmanifest", "./icon-192.png", "./icon-512.png", "./apple-touch-icon.png"];
self.addEventListener("install", e => { e.waitUntil(caches.open(KHO).then(c => c.addAll(GOC)).then(() => self.skipWaiting())); });
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== KHO).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  const r = e.request;
  if (r.method !== "GET") return;
  const trang = r.mode === "navigate" || r.url.endsWith(".html") || r.url.endsWith("/");
  if (trang) {            // trang chính: mạng trước, lỗi thì lấy bản lưu
    e.respondWith(fetch(r.url, {cache: "no-store"}).then(res => { const b = res.clone(); caches.open(KHO).then(c => c.put("./index.html", b)); return res; })
      .catch(() => caches.match("./index.html")));
    return;
  }
  e.respondWith(caches.match(r).then(c => c || fetch(r).then(res => {    // ảnh, font: lưu lại dùng dần
    if (res.ok && (r.url.startsWith(self.location.origin) || r.url.includes("fonts."))) { const b = res.clone(); caches.open(KHO).then(k => k.put(r, b)); }
    return res;
  }).catch(() => c)));
});
