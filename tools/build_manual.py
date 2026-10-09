#!/usr/bin/env python3
"""Build the public PMS/POS manual from self-contained local HTML sources."""
import json
from pathlib import Path
from build_local import build

WEB_ROOT = Path(__file__).resolve().parents[1]

def manifest(version: str) -> dict:
    return {
        "id": "./",
        "name": "Manual de Endevour PMS y Endevour POS",
        "short_name": "Endevour Manual",
        "description": "Manual operativo de Endevour PMS y Endevour POS, disponible también sin conexión.",
        "lang": "es-MX",
        "dir": "ltr",
        "start_url": "./#/",
        "scope": "./",
        "display": "standalone",
        "background_color": "#F4F8FF",
        "theme_color": "#1E90FF",
        "orientation": "any",
        "prefer_related_applications": False,
        "icons": [
            {"src": "assets/icons/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": "assets/icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {"src": "assets/icons/maskable-192.png", "sizes": "192x192", "type": "image/png", "purpose": "maskable"},
            {"src": "assets/icons/maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
        "shortcuts": [
            {"name": "Endevour PMS", "url": "./#/pms"},
            {"name": "Endevour POS", "url": "./#/pos"},
        ],
        "version": version,
    }


def make_service_worker(version: str, precache: list[str]) -> None:
    paths_json = json.dumps(precache, ensure_ascii=False, indent=2)
    worker = f'''"use strict";

const CACHE_PREFIX = "she-webmanual-";
const CACHE_NAME = `${{CACHE_PREFIX}}{version}`;
const PRECACHE = {paths_json};

const asUrl = (path) => new URL(path, self.location.href).href;

self.addEventListener("install", (event) => {{
  event.waitUntil((async () => {{
    const cache = await caches.open(CACHE_NAME);
    const batchSize = 14;
    for (let index = 0; index < PRECACHE.length; index += batchSize) {{
      const batch = PRECACHE.slice(index, index + batchSize).map(asUrl);
      await cache.addAll(batch);
    }}
  }})());
}});

self.addEventListener("activate", (event) => {{
  event.waitUntil((async () => {{
    const names = await caches.keys();
    await Promise.all(names
      .filter((name) => name.startsWith(CACHE_PREFIX) && name !== CACHE_NAME)
      .map((name) => caches.delete(name)));
    await self.clients.claim();
  }})());
}});

self.addEventListener("message", (event) => {{
  if (event.data?.type === "SKIP_WAITING") self.skipWaiting();
  if (event.data?.type === "GET_VERSION") event.source?.postMessage({{ type: "VERSION", version: "{version}" }});
}});

self.addEventListener("fetch", (event) => {{
  const request = event.request;
  if (request.method !== "GET") return;
  const url = new URL(request.url);
  const scope = new URL(self.registration.scope);
  if (url.origin !== scope.origin || !url.pathname.startsWith(scope.pathname)) return;

  event.respondWith((async () => {{
    const cached = await caches.match(request, {{ ignoreSearch: request.mode === "navigate" }});
    if (cached) {{
      event.waitUntil(fetch(request).then(async (response) => {{
        if (response.ok) {{
          const cache = await caches.open(CACHE_NAME);
          await cache.put(request, response.clone());
        }}
      }}).catch(() => undefined));
      return cached;
    }}
    try {{
      const response = await fetch(request);
      if (response.ok) {{
        const cache = await caches.open(CACHE_NAME);
        await cache.put(request, response.clone());
      }}
      return response;
    }} catch (error) {{
      if (request.mode === "navigate") return caches.match(asUrl("index.html"));
      throw error;
    }}
  }})());
}});
'''
    (WEB_ROOT / "sw.js").write_text(worker, encoding="utf-8", newline="\n")


def main():
    build(manifest, make_service_worker)


if __name__ == "__main__":
    main()
