// 앱 껍데기만 캐시. 회차 목록·음성은 항상 네트워크 우선.
const CACHE = "briefing-v1";
const SHELL = ["./", "index.html", "style.css", "app.js", "icon.svg", "icon-512.png", "manifest.webmanifest"];
self.addEventListener("install", (e) => e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL))));
self.addEventListener("activate", (e) => e.waitUntil(
  caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k))))));
self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;
  if (url.pathname.endsWith(".mp3")) return; // 음성은 브라우저가 직접(Range 요청)
  e.respondWith(fetch(e.request).then((r) => {
    if (r.ok && SHELL.some((s) => url.pathname.endsWith(s.replace("./", "/")))) {
      const copy = r.clone(); caches.open(CACHE).then((c) => c.put(e.request, copy));
    }
    return r;
  }).catch(() => caches.match(e.request)));
});
