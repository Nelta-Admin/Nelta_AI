const CACHE_NAME = "orbit-shell-v41";
const APP_SHELL = ["/", "/styles.css", "/i18n.js", "/app-chat.js", "/app-dev.js", "/manifest.webmanifest", "/orbit.svg", "/orbit-256.png", "/orbit-512.png", "/orbit-splash-512.png", "/NeltaSans-Regular.woff2", "/NeltaSans-Bold.woff2"];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => cache.addAll(APP_SHELL.map((path) => new Request(path, { cache: "reload" }))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((key) => key !== CACHE_NAME && key.startsWith("orbit-shell-")).map((key) => caches.delete(key))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("message", (event) => {
  if (event.data && event.data.type === "SKIP_WAITING") {
    self.skipWaiting();
  }
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  const url = new URL(request.url);
  if (
    request.method !== "GET" ||
    url.origin !== self.location.origin ||
    url.pathname.startsWith("/api/") ||
    url.pathname === "/version.json" ||
    url.pathname === "/service-worker.js"
  ) {
    return;
  }
  const matchCurrentCache = async (key) => {
    const cache = await caches.open(CACHE_NAME);
    return cache.match(key);
  };
  if (request.mode === "navigate") {
    event.respondWith(
      fetch(request).then((response) => {
        if (response.status === 200 && response.type === "basic" && (url.pathname === "/" || url.pathname === "/index.html")) {
          const copy = response.clone();
          event.waitUntil(caches.open(CACHE_NAME).then((cache) => cache.put("/", copy)).catch(() => {}));
        }
        return response;
      }).catch(async () => (await matchCurrentCache("/")) || new Response("오프라인 상태입니다. 네트워크를 확인한 뒤 다시 시도해 주세요.", { status: 503, headers: { "Content-Type": "text/plain; charset=utf-8" } }))
    );
    return;
  }
  const isCacheableAsset = !url.search && (APP_SHELL.includes(url.pathname) || /\.(?:css|js|svg|png|ico|webmanifest|woff2|ttf)$/i.test(url.pathname));
  event.respondWith(
    fetch(request).then((response) => {
      if (isCacheableAsset && response.status === 200 && response.type === "basic") {
        const copy = response.clone();
        event.waitUntil(caches.open(CACHE_NAME).then((cache) => cache.put(request, copy)).catch(() => {}));
      }
      return response;
    }).catch(async () => (await matchCurrentCache(request)) || (await matchCurrentCache(url.pathname)) || new Response("Offline", { status: 504 }))
  );
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const targetUrl = (event.notification && event.notification.data && event.notification.data.url) || "/";
  event.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((clientList) => {
      for (const client of clientList) {
        try {
          if (new URL(client.url).origin === self.location.origin && "focus" in client) {
            return client.focus();
          }
        } catch (_) {}
      }
      if (self.clients.openWindow) {
        return self.clients.openWindow(targetUrl);
      }
      return undefined;
    })
  );
});
