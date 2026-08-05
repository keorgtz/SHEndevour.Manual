# Manual web de EndevourPMS

Sitio estático, interactivo e instalable generado desde `SHEUserManual`.

## Publicación

Copie todo el contenido de esta carpeta al directorio público de su servidor. Puede instalarse como PWA cuando se sirve mediante HTTPS; `localhost` también se admite durante pruebas.

El manual utiliza rutas hash, por lo que puede publicarse en cualquier subcarpeta sin reglas de reescritura. Asegúrese de enlazar la carpeta con `/` al final o directamente su `index.html`.

## Actualizar el contenido

Desde esta carpeta ejecute:

```powershell
python tools/build_manual.py
python tools/validate_manual.py
```

Desde la raíz del repositorio use `python SHEndevour.WebManual/tools/build_manual.py` y `python SHEndevour.WebManual/tools/validate_manual.py`. El generador vuelve a leer los Markdown, reconstruye las 138 páginas públicas, el índice de búsqueda, el manifest y la caché offline. El validador deja el resultado reproducible en `quality-report.json`.

No requiere Node, frameworks, CDN ni servicios externos. Python y Pillow se usan únicamente durante la generación; no son necesarios en el servidor.

Consulte [DEPLOYMENT.md](DEPLOYMENT.md) para encabezados y tipos MIME recomendados.

## Despliegue en SHEServer con Docker

El `Dockerfile` y `docker-compose.yml` incluidos siguen la misma arquitectura de `SHEWeb`: el contenedor se conecta a la red externa `proxy`, expone únicamente el puerto interno `8080` y queda accesible para Nginx Proxy Manager como `she-endevour-manual:8080`.

```bash
docker network inspect proxy >/dev/null 2>&1 || docker network create proxy
docker compose up -d --build
docker compose ps
```
