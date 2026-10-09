# Actualización incremental de PMS y POS

`coverage.json` guarda por separado las versiones de operación pública cubiertas: PMS **5.9.9.16** y POS **1.0.3.5**, revisadas el 2026-10-09. La edición/hash del sitio sirve para la caché y no representa una versión de las aplicaciones.

## Antes de actualizar

Desde el manual:

```powershell
python tools/check_updates.py --check
```

El comando es de lectura. Compara versión en csproj/App, entradas de todos los changelogs y huellas de fuentes relevantes. Informa versiones nuevas, entradas editadas/eliminadas o incorporadas al historial y archivos cambiados aunque no haya una nueva versión. Salida 0: sin diferencias; 1: requiere revisión; 2: evidencia ausente o inconsistente. `--repo` permite indicar la raíz de Endevour cuando no es la carpeta padre.

Lea únicamente las entradas pendientes y los archivos afectados con sus dependencias necesarias. POS usa pantallas de PMS y servicios compartidos: cambios en esos archivos también deben revisarse para POS. Se excluyen bin/obj y los proyectos WPF temporales *_wpftmp.csproj para que una compilación concurrente no genere pendientes falsos. Las huellas requieren leer bytes para comparar; no implican releer todo el código en el contexto del agente.

## Documentar y cerrar una actualización

1. Edite los HTML canónicos de `sources/pages/`; agregue rutas/módulos en `sources/catalog.json` cuando corresponda. No edite solo `content/pages/`.
2. Mantenga el producto de cada página/módulo y conserve rutas y anclas publicadas. `legacy-links.json` protege los enlaces del manual original; para páginas posteriores, amplíe esa lista antes de reemplazar su estructura.
3. Guarde una revisión fechada en `maintenance/review-YYYY-MM-DD.json`: producto, versiones, rutas, fuentes verificadas, exclusiones y limitaciones. Distinga cambios documentados, comportamiento ya cubierto y cambios sin impacto operativo público. No copie funciones internas al sitio.
4. Ejecute build, validación, pruebas del comparador y revisión de navegación/búsqueda/responsive. Corrija las contradicciones en las instrucciones anteriores, no solo agregue notas al final.
5. Solo después de revisar y validar, actualice **el producto realmente cubierto** en `coverage.json`: `coveredVersion`, `reviewedOn`, rutas y huellas/entradas observadas. `python tools/check_updates.py --snapshot` imprime la observación para preparar ese cambio; no escribe ni aprueba el checkpoint. Mantenga los recibos anteriores para conservar el historial.
6. Actualice también la versión mostrada en las fuentes de inicio y README. Reconstruya con el checkpoint final y vuelva a validar; actualice las reglas espejo, memoria compartida y resumen diario cuando corresponda.

Una publicación incompleta del changelog, una corrección bajo la misma versión o un cambio de pantalla compartida exige revisión antes de avanzar el checkpoint. Una compilación del manual nunca toma automáticamente la última versión de las aplicaciones.

## Evidencia inicial y alcance

`source-inventory.json` registra 298 superficies XAML y sus etiquetas/acciones para la auditoría inicial. `review-2026-10-09.json` relaciona procedimientos y fuentes revisadas. Los changelogs históricos se conservan como huellas para detectar cambios posteriores; no se afirma que cada publicación histórica haya sido probada individualmente.

El alcance es la operación pública. Se conserva la exclusión de administración avanzada del manual anterior. Las transacciones de escritorio, bases de datos, impresión física, envío real y timbrado no se ejecutaron durante esta revisión. Los tres reportes de POS que actualmente muestran En construcción se documentan como pendientes de implementación en la aplicación.

Estos archivos son mantenimiento del manual, no contenido público ni configuración de las aplicaciones. El Dockerfile publica solo los recursos de ejecución previstos.
