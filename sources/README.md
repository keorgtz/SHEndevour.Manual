# Fuentes locales del manual

`pages/*.html` son los documentos editables y `catalog.json` define rutas, módulos y producto (`pms`, `pos` o `shared`). Las 138 páginas originales se recuperaron del sitio existente porque la antigua carpeta SHEUserManual no estaba presente. Se conservó el HTML, sus anclas, tablas, tareas y diagramas sin convertirlos a otro formato.

El generador copia esos fragmentos y deriva títulos, encabezados e índice de búsqueda; no depende de Endevour ni de una carpeta externa para construir. Los iconos existentes también son recursos propios del manual.

Mantenga un artículo `manual-article` con `data-route`, exactamente un H1 y encabezados con IDs únicos. Cada encabezado lleva su enlace relativo hash `#/ruta?seccion=ancla`. No agregue scripts, estilos o handlers inline a las páginas. Las rutas de `content/pages/` son resultados generados: los cambios deben hacerse aquí.

Vea [mantenimiento incremental](../maintenance/README.md) antes de cambiar la versión cubierta de un producto.
