# Manual web de Endevour PMS y Endevour POS

Sitio estático, interactivo e instalable generado desde fuentes locales en `sources/`.

## Publicación

Copie todo el contenido de esta carpeta al directorio público de su servidor. Puede instalarse como PWA cuando se sirve mediante HTTPS; `localhost` también se admite durante pruebas.

El manual utiliza rutas hash, por lo que puede publicarse en cualquier subcarpeta sin reglas de reescritura. Asegúrese de enlazar la carpeta con `/` al final o directamente su `index.html`.

## Actualizar el contenido

Desde esta carpeta ejecute:

```powershell
python tools/build_manual.py
python tools/validate_manual.py
```

Desde la raíz del repositorio use `python SHEndevour.WebManual/tools/build_manual.py` y `python SHEndevour.WebManual/tools/validate_manual.py`. El generador lee los HTML canónicos y su catálogo local, reconstruye las 159 páginas públicas, el índice de búsqueda por producto, el manifest y la caché offline. Conserva los enlaces anteriores. El validador deja el resultado reproducible en `quality-report.json`.

Node se utiliza solo para verificar la sintaxis JavaScript durante la validación. El sitio no requiere frameworks, CDN ni servicios externos. Python genera el sitio; Pillow comprueba los iconos durante la validación. No son necesarios en el servidor.

Consulte [DEPLOYMENT.md](DEPLOYMENT.md) para encabezados y tipos MIME recomendados.

## Despliegue en SHEServer con Docker

El `Dockerfile` y `docker-compose.yml` incluidos siguen la misma arquitectura de `SHEWeb`: el contenedor se conecta a la red externa `proxy`, expone únicamente el puerto interno `8080` y queda accesible para Nginx Proxy Manager como `she-endevour-manual:8080`.

```bash
docker network inspect proxy >/dev/null 2>&1 || docker network create proxy
docker compose up -d --build
docker compose ps
```

## Versiones cubiertas y próximas actualizaciones

- Endevour PMS: **5.9.9.16**.
- Endevour POS: **1.0.3.5**.

La navegación, búsqueda y páginas de inicio están separadas por producto. Estos valores indican el código revisado por el manual y son independientes de la edición de caché del sitio.

Ejecute `python tools/check_updates.py --check` antes de actualizar; consulte [maintenance/README.md](maintenance/README.md) y `maintenance/coverage.json`. El comparador identifica cambios desde la última revisión, incluidas correcciones bajo la misma versión. No modifica las aplicaciones ni avanza el checkpoint por sí solo.

Las fuentes y herramientas de mantenimiento no se publican en la imagen Docker. La construcción del sitio funciona con esta carpeta sola; la comparación incremental necesita la raíz de Endevour como carpeta padre o mediante `--repo`.
