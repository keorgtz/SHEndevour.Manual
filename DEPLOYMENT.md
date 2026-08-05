# Recomendaciones de publicación

## Despliegue recomendado en SHEServer

Esta carpeta ya contiene una imagen Nginx estática y un Compose compatible con la arquitectura actual de `SHEWeb`.

1. Copie o clone el proyecto en el servidor; por ejemplo, dentro de `/root/docker/apps/SHEndevour/SHEndevour.WebManual`.
2. Entre a la carpeta del manual.
3. Compruebe que exista la red compartida `proxy`.
4. Construya y levante el contenedor.

```bash
cd /root/docker/apps/SHEndevour/SHEndevour.WebManual
docker network inspect proxy >/dev/null 2>&1 || docker network create proxy
docker compose up -d --build
docker compose ps
docker inspect --format='{{json .State.Health}}' she-endevour-manual
```

En Nginx Proxy Manager cree un **Proxy Host** con estos valores:

| Campo | Valor |
|---|---|
| Domain Names | El dominio elegido; por ejemplo `manual.endevour.mx` |
| Scheme | `http` |
| Forward Hostname / IP | `she-endevour-manual` |
| Forward Port | `8080` |
| WebSockets Support | No es necesario |
| Block Common Exploits | Activado |
| SSL Certificate | Certificado correspondiente al dominio |
| Force SSL | Activado |
| HTTP/2 Support | Activado |

El contenedor usa `expose`, no `ports`: el puerto `8080` sólo está disponible para los demás contenedores de la red `proxy`, igual que los servicios de `SHEWeb`.

### Actualizar el manual

```bash
cd /root/docker/apps/SHEndevour
git pull
cd SHEndevour.WebManual
docker compose up -d --build
docker image prune -f
```

Antes de reemplazar la versión activa puede ejecutar `python tools/validate_manual.py`. Si Python no está instalado en el servidor, ejecute la validación en el equipo de desarrollo antes de subir los archivos.

### Diagnóstico

```bash
docker compose ps
docker compose logs --tail 100 she-manual
docker exec she-endevour-manual wget -qO- http://127.0.0.1:8080/healthz
docker network inspect proxy
```

Si Nginx Proxy Manager devuelve `502 Bad Gateway`, compruebe que el contenedor esté saludable, que ambos contenedores pertenezcan a `proxy` y que el destino sea exactamente `she-endevour-manual:8080`.

## Requisitos

- Sirva esta carpeta mediante HTTPS para habilitar instalación y modo sin conexión.
- Redirija `/manual` a `/manual/`, o enlace directamente `/manual/index.html`.
- No cambie las rutas relativas de `assets`, `content`, `manifest.webmanifest` ni `sw.js`.

## Tipos MIME

| Extensión | Tipo recomendado |
|---|---|
| `.webmanifest` | `application/manifest+json` |
| `.json` | `application/json; charset=utf-8` |
| `.js` | `text/javascript; charset=utf-8` |
| `.css` | `text/css; charset=utf-8` |
| `.png` | `image/png` |

## Caché HTTP

- `index.html`, `sw.js` y `manifest.webmanifest`: `Cache-Control: no-cache`.
- `assets/` y `content/`: puede usar caché pública; el service worker controla la versión offline.

## Encabezados de seguridad sugeridos

```text
Content-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; font-src 'self'; worker-src 'self'; manifest-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'self'
X-Content-Type-Options: nosniff
Referrer-Policy: no-referrer
Permissions-Policy: camera=(), microphone=(), geolocation=()
```

## Verificación rápida

1. Abra el índice mediante HTTPS.
2. Navegue a Rack y a un procedimiento interno.
3. Use la búsqueda con un término sin acento, por ejemplo `huesped`.
4. Instale el manual cuando el navegador ofrezca la opción.
5. Active modo sin conexión y repita la navegación y búsqueda.
