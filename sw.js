// Lưu sổ tay để xem offline.
// Trang chính: thử mạng tối đa 3 giây (hỏi máy chủ có bản mới không, không tải lại nếu không đổi);
// mạng chậm quá thì mở ngay bản đã lưu, bản mới vẫn tải ngầm cho lần mở sau.
// Chi tiết từng mã (ma/XXX.json?v=...): mỗi lần quét có mã phiên bản mới nên lấy bản lưu trước, không có mới tải.
const KHO = "so-tay-ma-v3";
const GOC = ["./", "./index.html", "./manifest.webmanifest", "./icon-192.png", "./icon-512.png", "./apple-touch-icon.png"];
const CHO_MANG = 3000;

self.addEventListener("install", e => {
  e.waitUntil(caches.open(KHO).then(c => Promise.all(GOC.map(u => c.add(u).catch(() => {})))).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== KHO).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});

function layTrang(e) {
  const mang = fetch(e.request.url, {cache: "no-cache"}).then(res => {
    if (res.ok) { const b = res.clone(); e.waitUntil(caches.open(KHO).then(c => c.put("./index.html", b))); }
    return res;
  });
  e.waitUntil(mang.catch(() => {}));
  return caches.match("./index.html").then(luu => {
    if (!luu) return mang;
    const het = new Promise(ok => setTimeout(() => ok(luu), CHO_MANG));
    return Promise.race([mang.then(r => r.ok ? r : luu).catch(() => luu), het]);
  });
}

function layMa(e) {
  const r = e.request;
  return caches.open(KHO).then(c => c.match(r).then(luu => luu || fetch(r).then(res => {
    if (res.ok) {
      const u = new URL(r.url), b = res.clone();
      // bỏ bản cũ của cùng mã (phiên bản ?v= trước) rồi lưu bản mới
      e.waitUntil(c.keys().then(ks => Promise.all(ks.filter(k => { const x = new URL(k.url); return x.pathname === u.pathname && x.search !== u.search; }).map(k => c.delete(k))))
        .then(() => c.put(r, b)));
    }
    return res;
  })));
}

self.addEventListener("fetch", e => {
  const r = e.request;
  if (r.method !== "GET") return;
  const u = new URL(r.url);
  if (r.mode === "navigate" || u.pathname.endsWith(".html") || u.pathname.endsWith("/")) return e.respondWith(layTrang(e));
  if (u.origin === self.location.origin && /\/ma\/[^/]+\.json$/.test(u.pathname)) return e.respondWith(layMa(e));
  e.respondWith(caches.match(r).then(c => c || fetch(r).then(res => {    // ảnh, font: lưu lại dùng dần
    if (res.ok && (r.url.startsWith(self.location.origin) || r.url.includes("fonts."))) { const b = res.clone(); caches.open(KHO).then(k => k.put(r, b)); }
    return res;
  })));
});
