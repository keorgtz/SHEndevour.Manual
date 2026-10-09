"use strict";

const CACHE_PREFIX = "she-webmanual-";
const CACHE_NAME = `${CACHE_PREFIX}8c17d480c9af`;
const PRECACHE = [
  "./",
  "index.html",
  "offline.html",
  "manifest.webmanifest",
  "assets/css/app.css",
  "assets/js/app.js",
  "assets/version.json",
  "content/catalog.json",
  "content/search-index.json",
  "assets/icons/apple-touch-icon-180.png",
  "assets/icons/brand-black.png",
  "assets/icons/favicon-32.png",
  "assets/icons/icon-192.png",
  "assets/icons/icon-512.png",
  "assets/icons/maskable-192.png",
  "assets/icons/maskable-512.png",
  "content/pages/home.html",
  "content/pages/pms.html",
  "content/pages/00-guia-general.html",
  "content/pages/00-guia-general--convenciones.html",
  "content/pages/00-guia-general--como-leer-cada-procedimiento.html",
  "content/pages/00-guia-general--permisos-configuracion-y-estados.html",
  "content/pages/00-guia-general--seguridad-y-buenas-practicas.html",
  "content/pages/00-guia-general--solucion-de-problemas.html",
  "content/pages/01-inicio-y-navegacion.html",
  "content/pages/01-inicio-y-navegacion--01-iniciar-sesion.html",
  "content/pages/01-inicio-y-navegacion--02-vista-principal-y-navegacion.html",
  "content/pages/01-inicio-y-navegacion--03-resumen-del-dia.html",
  "content/pages/01-inicio-y-navegacion--04-sesion-actualizacion-y-salida.html",
  "content/pages/01-inicio-y-navegacion--flujos.html",
  "content/pages/01-inicio-y-navegacion--matriz-cobertura.html",
  "content/pages/01-inicio-y-navegacion--05-forecast-y-novedades.html",
  "content/pages/02-rack.html",
  "content/pages/02-rack--01-entender-el-rack.html",
  "content/pages/02-rack--02-buscar-filtrar-y-pisos.html",
  "content/pages/02-rack--03-registro-directo.html",
  "content/pages/02-rack--04-reserva-de-hoy-y-grupos.html",
  "content/pages/02-rack--05-habitacion-ocupada.html",
  "content/pages/02-rack--06-limpieza-desde-rack.html",
  "content/pages/02-rack--07-mantenimiento-y-bloqueo.html",
  "content/pages/02-rack--08-menu-tres-puntos.html",
  "content/pages/02-rack--09-diseno-del-rack.html",
  "content/pages/02-rack--10-acciones-superiores-y-reportes.html",
  "content/pages/02-rack--flujos.html",
  "content/pages/02-rack--matriz-cobertura.html",
  "content/pages/02-rack--09-preasignaciones-y-cuentas-maestras.html",
  "content/pages/03-disponibilidad.html",
  "content/pages/03-disponibilidad--01-planificador-por-habitacion.html",
  "content/pages/03-disponibilidad--02-visores-del-planificador.html",
  "content/pages/03-disponibilidad--03-disponibilidad-por-tipo.html",
  "content/pages/03-disponibilidad--04-detalle-e-impresion.html",
  "content/pages/03-disponibilidad--flujos.html",
  "content/pages/03-disponibilidad--matriz-cobertura.html",
  "content/pages/04-reservaciones.html",
  "content/pages/04-reservaciones--01-pantalla-consulta-y-filtros.html",
  "content/pages/04-reservaciones--02-crear-reservacion.html",
  "content/pages/04-reservaciones--03-modificar-cancelar-y-reactivar.html",
  "content/pages/04-reservaciones--04-estado-de-cuenta-confirmacion-y-tarjeta.html",
  "content/pages/04-reservaciones--05-notas-historico-y-trazabilidad.html",
  "content/pages/04-reservaciones--matriz-cobertura.html",
  "content/pages/04-reservaciones--06-opciones-fechas-y-desayunos.html",
  "content/pages/05-registros-y-caja-recepcion.html",
  "content/pages/05-registros-y-caja-recepcion--01-pantalla-caja-recepcion.html",
  "content/pages/05-registros-y-caja-recepcion--02-registro-directo-caja-y-rack.html",
  "content/pages/05-registros-y-caja-recepcion--03-registro-con-reservacion-y-modificacion.html",
  "content/pages/05-registros-y-caja-recepcion--04-estado-de-cuenta.html",
  "content/pages/05-registros-y-caja-recepcion--05-movimientos-cargos-pagos-ajustes-y-traspasos.html",
  "content/pages/05-registros-y-caja-recepcion--06-dias-extras-destinos-y-cuenta-maestra.html",
  "content/pages/05-registros-y-caja-recepcion--07-checkout-cancelacion-notas-e-historico.html",
  "content/pages/05-registros-y-caja-recepcion--08-selectores-y-subdialogos.html",
  "content/pages/05-registros-y-caja-recepcion--matriz-cobertura.html",
  "content/pages/05-registros-y-caja-recepcion--08-traspasos-y-salida-actuales.html",
  "content/pages/06-grupos-de-huespedes.html",
  "content/pages/06-grupos-de-huespedes--01-pantalla-alta-edicion-y-cancelacion.html",
  "content/pages/06-grupos-de-huespedes--02-detalle-reservas-registros-y-cuenta-maestra.html",
  "content/pages/06-grupos-de-huespedes--03-llegada-del-grupo.html",
  "content/pages/06-grupos-de-huespedes--matriz-cobertura.html",
  "content/pages/06-grupos-de-huespedes--07-acciones-en-masa.html",
  "content/pages/07-cuentas-al-margen.html",
  "content/pages/07-cuentas-al-margen--01-pantalla-y-alta.html",
  "content/pages/07-cuentas-al-margen--02-modificar-cancelar-y-vincular.html",
  "content/pages/07-cuentas-al-margen--03-estado-de-cuenta-y-movimientos.html",
  "content/pages/07-cuentas-al-margen--04-liberadas-notas-historico-y-reportes.html",
  "content/pages/07-cuentas-al-margen--matriz-cobertura.html",
  "content/pages/08-ama-de-llaves.html",
  "content/pages/08-ama-de-llaves--01-tablero-estados-y-filtros.html",
  "content/pages/08-ama-de-llaves--02-camaristas-en-turno.html",
  "content/pages/08-ama-de-llaves--03-asignar-reasignar-y-quitar.html",
  "content/pages/08-ama-de-llaves--04-iniciar-terminar-y-profunda.html",
  "content/pages/08-ama-de-llaves--05-asignacion-rapida.html",
  "content/pages/08-ama-de-llaves--06-huesped-y-discrepancias.html",
  "content/pages/08-ama-de-llaves--07-historial-y-bitacora.html",
  "content/pages/08-ama-de-llaves--08-reportes.html",
  "content/pages/08-ama-de-llaves--matriz-cobertura.html",
  "content/pages/09-mantenimientos.html",
  "content/pages/09-mantenimientos--01-consultar-y-filtrar-activos.html",
  "content/pages/09-mantenimientos--02-agregar-desde-el-modulo.html",
  "content/pages/09-mantenimientos--03-modificar-y-liberar.html",
  "content/pages/09-mantenimientos--04-operaciones-desde-rack.html",
  "content/pages/09-mantenimientos--05-historico-y-reportes.html",
  "content/pages/09-mantenimientos--matriz-cobertura.html",
  "content/pages/10-gastos.html",
  "content/pages/10-gastos--01-consultar-y-filtrar.html",
  "content/pages/10-gastos--02-agregar-gasto-o-retiro.html",
  "content/pages/10-gastos--03-modificar-y-eliminar.html",
  "content/pages/10-gastos--04-reporte.html",
  "content/pages/10-gastos--matriz-cobertura.html",
  "content/pages/11-auditoria-y-cierre.html",
  "content/pages/11-auditoria-y-cierre--01-movimientos-filtros-y-detalle.html",
  "content/pages/11-auditoria-y-cierre--02-resumenes-y-graficas.html",
  "content/pages/11-auditoria-y-cierre--03-guia-integrada.html",
  "content/pages/11-auditoria-y-cierre--04-reporte-de-auditoria.html",
  "content/pages/11-auditoria-y-cierre--05-cargo-de-rentas.html",
  "content/pages/11-auditoria-y-cierre--06-cierre-contable.html",
  "content/pages/11-auditoria-y-cierre--07-aviso-automatico.html",
  "content/pages/11-auditoria-y-cierre--matriz-cobertura.html",
  "content/pages/12-facturacion.html",
  "content/pages/12-facturacion--consultar-comprobantes.html",
  "content/pages/12-facturacion--clientes-receptores.html",
  "content/pages/12-facturacion--generar-factura.html",
  "content/pages/12-facturacion--generar-complemento-pago.html",
  "content/pages/12-facturacion--cancelar-cfdi.html",
  "content/pages/12-facturacion--matriz-cobertura.html",
  "content/pages/12-facturacion--opciones-extras-y-regenerar-pdf.html",
  "content/pages/13-configuracion-y-seguridad.html",
  "content/pages/13-configuracion-y-seguridad--general-turnos-correo.html",
  "content/pages/13-configuracion-y-seguridad--usuarios-roles-permisos.html",
  "content/pages/13-configuracion-y-seguridad--habitaciones-tarifas-limpieza.html",
  "content/pages/13-configuracion-y-seguridad--cuentas-impuestos-destinos.html",
  "content/pages/13-configuracion-y-seguridad--mercado-agencias-asociados.html",
  "content/pages/13-configuracion-y-seguridad--facturacion-reportes-restaurante-licencia.html",
  "content/pages/13-configuracion-y-seguridad--matriz-cobertura.html",
  "content/pages/13-configuracion-y-seguridad--panel-actual-y-catalogos.html",
  "content/pages/13-configuracion-y-seguridad--api-y-sesiones.html",
  "content/pages/13-configuracion-y-seguridad--correo-y-layouts.html",
  "content/pages/13-configuracion-y-seguridad--inventario-de-items.html",
  "content/pages/14-reportes.html",
  "content/pages/14-reportes--01-centro-de-reportes.html",
  "content/pages/14-reportes--02-reportes-por-modulo.html",
  "content/pages/14-reportes--03-filtros-vista-previa-impresion-y-exportacion.html",
  "content/pages/14-reportes--04-administracion-de-plantillas-repx.html",
  "content/pages/14-reportes--05-reportes-dinamicos-administradores.html",
  "content/pages/14-reportes--06-solucion-de-problemas.html",
  "content/pages/14-reportes--07-tickets-impresion-y-diseno.html",
  "content/pages/14-reportes--08-fichas-detalladas-de-cada-reporte.html",
  "content/pages/14-reportes--09-procedimientos-administrativos-campo-por-campo.html",
  "content/pages/14-reportes--matriz-cobertura.html",
  "content/pages/14-reportes--10-reportes-y-filtros-actuales.html",
  "content/pages/17-referencia.html",
  "content/pages/17-referencia--glosario.html",
  "content/pages/17-referencia--preguntas-frecuentes.html",
  "content/pages/17-referencia--matriz-cobertura-global.html",
  "content/pages/pos.html",
  "content/pages/15-restaurante.html",
  "content/pages/15-restaurante--01-acceso-y-rack-de-mesas.html",
  "content/pages/15-restaurante--02-cuentas-cheques-y-estados.html",
  "content/pages/15-restaurante--03-pedidos-y-comandas.html",
  "content/pages/15-restaurante--04-movimientos-y-ajustes.html",
  "content/pages/15-restaurante--05-cobro-y-cargo-a-habitacion.html",
  "content/pages/15-restaurante--06-division-traspasos-y-unificacion.html",
  "content/pages/15-restaurante--07-historial-y-supervision.html",
  "content/pages/15-restaurante--08-catalogos-y-configuracion.html",
  "content/pages/15-restaurante--09-problemas-frecuentes.html",
  "content/pages/15-restaurante--10-procedimientos-operativos-completos.html",
  "content/pages/15-restaurante--11-catalogos-procedimientos-completos.html",
  "content/pages/15-restaurante--12-procedimientos-especiales-completos.html",
  "content/pages/15-restaurante--matriz-cobertura.html",
  "content/pages/15-restaurante--13-buscador-y-solo-rapidos.html",
  "content/pages/pos-configuracion.html",
  "content/pages/pos-configuracion--horarios-y-listas.html",
  "content/pages/pos-configuracion--impresoras.html",
  "content/pages/pos-configuracion--cuentas-de-pago.html",
  "content/pages/pos-configuracion--usuarios-roles-licencia.html",
  "content/pages/pos-configuracion--platillos-e-imagenes.html",
  "content/pages/pos-reportes.html"
];

const asUrl = (path) => new URL(path, self.location.href).href;

self.addEventListener("install", (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE_NAME);
    const batchSize = 14;
    for (let index = 0; index < PRECACHE.length; index += batchSize) {
      const batch = PRECACHE.slice(index, index + batchSize).map(asUrl);
      await cache.addAll(batch);
    }
  })());
});

self.addEventListener("activate", (event) => {
  event.waitUntil((async () => {
    const names = await caches.keys();
    await Promise.all(names
      .filter((name) => name.startsWith(CACHE_PREFIX) && name !== CACHE_NAME)
      .map((name) => caches.delete(name)));
    await self.clients.claim();
  })());
});

self.addEventListener("message", (event) => {
  if (event.data?.type === "SKIP_WAITING") self.skipWaiting();
  if (event.data?.type === "GET_VERSION") event.source?.postMessage({ type: "VERSION", version: "8c17d480c9af" });
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET") return;
  const url = new URL(request.url);
  const scope = new URL(self.registration.scope);
  if (url.origin !== scope.origin || !url.pathname.startsWith(scope.pathname)) return;

  event.respondWith((async () => {
    const cached = await caches.match(request, { ignoreSearch: request.mode === "navigate" });
    if (cached) {
      event.waitUntil(fetch(request).then(async (response) => {
        if (response.ok) {
          const cache = await caches.open(CACHE_NAME);
          await cache.put(request, response.clone());
        }
      }).catch(() => undefined));
      return cached;
    }
    try {
      const response = await fetch(request);
      if (response.ok) {
        const cache = await caches.open(CACHE_NAME);
        await cache.put(request, response.clone());
      }
      return response;
    } catch (error) {
      if (request.mode === "navigate") return caches.match(asUrl("index.html"));
      throw error;
    }
  })());
});
