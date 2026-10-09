#!/usr/bin/env python3
"""Auditoría reproducible del manual web estático de EndevourPMS."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from PIL import Image


WEB_ROOT = Path(__file__).resolve().parents[1]
from source_model import SOURCE_ROOT, load_sources
PAGES_ROOT = WEB_ROOT / "content" / "pages"
FORBIDDEN_RUNTIME = re.compile(
    r"\b(react|vue|angular|bootstrap|tailwind|jquery)\b|"
    r"unpkg\.com|cdn\.jsdelivr\.net|cdnjs\.cloudflare\.com",
    re.IGNORECASE,
)


class FragmentInspector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []
        self.hrefs: list[str] = []
        self.h1_count = 0
        self.tables = 0
        self.diagrams = 0
        self.task_boxes = 0
        self.inline_handlers: list[str] = []
        self.script_or_style = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        if attr_map.get("id"):
            self.ids.append(attr_map["id"] or "")
        if attr_map.get("href"):
            self.hrefs.append(attr_map["href"] or "")
        if tag == "h1":
            self.h1_count += 1
        elif tag == "table":
            self.tables += 1
        elif tag == "figure" and "process-diagram" in (attr_map.get("class") or "").split():
            self.diagrams += 1
        elif tag == "span" and "task-box" in (attr_map.get("class") or "").split():
            self.task_boxes += 1
        elif tag in {"script", "style"}:
            self.script_or_style = True
        self.inline_handlers.extend(name for name, _ in attrs if name.lower().startswith("on"))


def fail(message: str, failures: list[str]) -> None:
    failures.append(message)


def check(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        fail(message, failures)


def route_from_href(href: str) -> tuple[str, str]:
    value = href[1:] if href.startswith("#") else href
    parsed = urlsplit(value)
    route = unquote(parsed.path.lstrip("/")) or "/"
    anchor = unquote(parse_qs(parsed.query).get("seccion", [""])[0])
    return route, anchor


def is_table_separator(line: str) -> bool:
    cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell or "") for cell in cells)


def main() -> int:
    failures: list[str] = []
    checks: dict[str, object] = {}

    catalog_path = WEB_ROOT / "content" / "catalog.json"
    search_path = WEB_ROOT / "content" / "search-index.json"
    manifest_path = WEB_ROOT / "manifest.webmanifest"
    report_path = WEB_ROOT / "validation-report.json"
    for required in (catalog_path, search_path, manifest_path, report_path):
        check(required.is_file(), f"Falta el archivo requerido: {required.relative_to(WEB_ROOT)}", failures)
    if failures:
        print("\n".join(failures), file=sys.stderr)
        return 1

    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    search_index = json.loads(search_path.read_text(encoding="utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    generated_report = json.loads(report_path.read_text(encoding="utf-8"))
    pages: dict[str, dict[str, object]] = catalog["pages"]
    source_manifest, source_documents = load_sources()
    source_files = [document[0] for document in source_documents.values()]
    fragment_files = sorted(PAGES_ROOT.glob("*.html"))

    check(set(pages) == set(source_documents), "Source/catalog routes differ", failures)
    check(len(pages) == len(source_files), "El catálogo no conserva todos los documentos fuente", failures)
    check(len(fragment_files) == len(pages), "La cantidad de fragmentos HTML no coincide con el catálogo", failures)
    check(catalog["documentCount"] == len(pages), "documentCount del catálogo es incorrecto", failures)
    check(catalog["moduleCount"] == len(source_manifest["modules"]) == len(catalog["modules"]), "El índice no conserva los módulos fuente", failures)
    check(len(set(pages)) == len(pages), "Hay rutas duplicadas en el catálogo", failures)

    expected_routes = {"/" if key == "/" else key.lstrip("/") for key in pages}
    inspectors: dict[str, FragmentInspector] = {}
    internal_links = 0
    generated_tables = 0
    generated_diagrams = 0
    generated_tasks = 0

    for route_key, page in pages.items():
        route = "/" if route_key == "/" else route_key.lstrip("/")
        content_path = WEB_ROOT / str(page["content"])
        check(content_path.is_file(), f"No existe el contenido de la ruta {route}", failures)
        if not content_path.is_file():
            continue
        markup = content_path.read_text(encoding="utf-8")
        inspector = FragmentInspector()
        inspector.feed(markup)
        inspectors[route] = inspector
        check(inspector.h1_count == 1, f"{route}: debe tener exactamente un H1", failures)
        check(len(inspector.ids) == len(set(inspector.ids)), f"{route}: contiene identificadores HTML duplicados", failures)
        check(not inspector.script_or_style, f"{route}: contiene script o style embebido", failures)
        check(not inspector.inline_handlers, f"{route}: contiene manejadores JavaScript en línea", failures)
        check("```" not in markup, f"{route}: quedó una cerca Markdown sin convertir", failures)
        check(not re.search(r'href=["\'][^"\']+\.md(?:[#?][^"\']*)?["\']', markup, re.I), f"{route}: conserva un enlace Markdown", failures)
        generated_tables += inspector.tables
        generated_diagrams += inspector.diagrams
        generated_tasks += inspector.task_boxes
        for href in inspector.hrefs:
            if not href.startswith("#/"):
                continue
            internal_links += 1
            target_route, target_anchor = route_from_href(href)
            check(target_route in expected_routes, f"{route}: enlace hacia una ruta inexistente: {href}", failures)
            target = inspectors.get(target_route)
            if target_anchor and target is not None:
                check(target_anchor in target.ids, f"{route}: ancla inexistente: {href}", failures)

    # Segunda pasada: ahora todos los inspectores ya están disponibles para validar anclas cruzadas.
    for route, inspector in inspectors.items():
        for href in inspector.hrefs:
            if href.startswith("#/"):
                target_route, target_anchor = route_from_href(href)
                if target_anchor and target_route in inspectors:
                    check(target_anchor in inspectors[target_route].ids, f"{route}: ancla inexistente: {href}", failures)

    for route_key, page in pages.items():
        route = "/" if route_key == "/" else route_key.lstrip("/")
        inspector = inspectors.get(route)
        if inspector is None:
            continue
        for heading in page["headings"]:
            check(str(heading["anchor"]) in inspector.ids, f"{route}: encabezado del catálogo sin ancla HTML", failures)
        for neighbor_name in ("prev", "next"):
            neighbor = page[neighbor_name]
            if neighbor is not None:
                normalized = "/" if neighbor == "/" else str(neighbor).lstrip("/")
                check(normalized in expected_routes, f"{route}: navegación {neighbor_name} inválida", failures)

    # La cadena anterior/siguiente debe recorrer el manual entero sin ciclos ni saltos.
    visited: list[str] = []
    cursor: str | None = "/"
    while cursor is not None and cursor not in visited:
        visited.append(cursor)
        nxt = pages[cursor]["next"]
        cursor = None if nxt is None else ("/" if nxt == "/" else str(nxt).lstrip("/"))
    check(cursor is None, "La navegación anterior/siguiente contiene un ciclo", failures)
    check(set(visited) == expected_routes, "La navegación anterior/siguiente no cubre todas las páginas públicas", failures)

    source_texts = [document[1] for document in source_documents.values()]
    source_tables = sum(d[2].tables for d in source_documents.values())
    source_diagrams = sum(d[2].diagrams for d in source_documents.values())
    source_tasks = sum(d[2].tasks for d in source_documents.values())
    source_headings = sum(len(d[2].headings) for d in source_documents.values())
    check(source_tables == generated_tables, f"Tables: source={source_tables}, output={generated_tables}", failures)
    check(source_diagrams == generated_diagrams, "Source/output diagrams differ", failures)
    check(source_tasks == generated_tasks, "Source/output tasks differ", failures)
    check(source_headings == len(search_index), "Headings/search index count differs", failures)
    for route, (_, markup, _) in source_documents.items():
        check((WEB_ROOT / pages[route]["content"]).read_text(encoding="utf-8") == markup, f"Source/output differs: {route}", failures)
    legacy_links = json.loads((WEB_ROOT / "maintenance/legacy-links.json").read_text(encoding="utf-8"))
    for route, anchors in legacy_links.items():
        check(route in pages, f"Published route disappeared: {route}", failures)
        if route in inspectors:
            check(set(anchors).issubset(inspectors[route].ids), f"Published anchors disappeared: {route}", failures)
    coverage = json.loads((WEB_ROOT / "maintenance/coverage.json").read_text(encoding="utf-8"))
    for key, product in coverage["products"].items():
        check(catalog["products"][key]["coveredVersion"] == product["coveredVersion"], f"Product checkpoint mismatch: {key}", failures)
        check(pages[key]["product"] == key, f"Wrong product home: {key}", failures)
        check(product["coveredVersion"] in source_documents[key][2].plain_text, f"Product home version missing: {key}", failures)
        check(product["coveredVersion"] in source_documents["/"][2].plain_text, f"Landing version missing: {key}", failures)
        for route in product["reviewedRoutes"]:
            check(route in pages and pages[route]["product"] in {key, "shared"}, f"Review route scope mismatch: {key}/{route}", failures)
    for module in catalog["modules"]:
        check(module["product"] in {"pms", "pos", "shared"}, "Unknown product module", failures)
        for page in module["pages"]:
            check(pages[page["route"]]["product"] == module["product"], "Mixed product module", failures)
    for entry in search_index:
        check(entry["product"] == pages[entry["route"]]["product"], "Search product differs from page", failures)
    check(sum(1 for item in search_index if not item["anchor"]) == len(pages), "Falta una entrada principal de búsqueda por documento", failures)
    direct_registration_entries = [item for item in search_index if item["route"] == "02-rack/03-registro-directo"]
    check(
        bool(direct_registration_entries)
        and any("huesped" in (item["text"] + item["title"]).lower() for item in direct_registration_entries),
        "La ficha de registro directo no quedó indexada correctamente",
        failures,
    )

    module_routes = {str(module["route"]) for module in catalog["modules"]}
    check(len(module_routes) == len(catalog["modules"]), "Hay módulos repetidos en la navegación", failures)
    for module in catalog["modules"]:
        check(bool(module["pages"]), f"El módulo {module['title']} quedó vacío", failures)
        check(str(module["route"]) in expected_routes, f"El módulo {module['title']} no tiene portada", failures)

    confidential_pattern = re.compile(
        r"administraci[oó]n avanzada|16-administracion-avanzada|modo gerencial|"
        r"reproceso|factura global|reporte totalitario|cola pendiente de correos|"
        r"correo pendiente|modo pro\b|promode\b|bypass de licencia|exesql\b",
        re.IGNORECASE,
    )
    public_manual_text = "\n".join(source_texts) + "\n" + catalog_path.read_text(encoding="utf-8") + "\n" + search_path.read_text(encoding="utf-8")
    public_manual_text += "\n" + "\n".join(path.read_text(encoding="utf-8") for path in fragment_files)
    check(confidential_pattern.search(public_manual_text) is None, "El manual público conserva referencias de administración avanzada", failures)
    check(not any(path.name.startswith("16-administracion-avanzada") for path in fragment_files), "Quedaron páginas HTML del módulo retirado", failures)

    check(manifest["start_url"] == "./#/", "start_url del PWA debe ser relativo", failures)
    check(manifest["scope"] == "./", "scope del PWA debe ser relativo", failures)
    check(manifest["display"] == "standalone", "El PWA debe abrir en modo standalone", failures)
    check(manifest["version"] == catalog["version"], "La versión del manifiesto no coincide", failures)
    for icon in manifest["icons"]:
        icon_path = WEB_ROOT / icon["src"]
        check(icon_path.is_file(), f"Falta el icono PWA {icon['src']}", failures)
        if icon_path.is_file():
            with Image.open(icon_path) as image:
                declared = tuple(int(value) for value in icon["sizes"].split("x"))
                check(image.size == declared, f"Tamaño incorrecto en {icon['src']}: {image.size}", failures)

    sw_text = (WEB_ROOT / "sw.js").read_text(encoding="utf-8")
    check(catalog["version"] in sw_text, "El service worker usa otra versión", failures)
    for page in pages.values():
        check(str(page["content"]) in sw_text, f"El service worker no precarga {page['content']}", failures)

    all_runtime_text = "\n".join(
        path.read_text(encoding="utf-8")
        for path in [WEB_ROOT / "index.html", WEB_ROOT / "offline.html", WEB_ROOT / "assets/css/app.css", WEB_ROOT / "assets/js/app.js", WEB_ROOT / "sw.js"]
    )
    index_text = (WEB_ROOT / "index.html").read_text(encoding="utf-8")
    app_js_text = (WEB_ROOT / "assets/js/app.js").read_text(encoding="utf-8")
    app_css_text = (WEB_ROOT / "assets/css/app.css").read_text(encoding="utf-8")
    check(FORBIDDEN_RUNTIME.search(all_runtime_text) is None, "Se encontró una dependencia de framework o CDN", failures)
    check(not re.search(r'(?:href|src)=["\']/|fetch\(["\']/', all_runtime_text), "Hay rutas absolutas incompatibles con subcarpetas", failures)
    check(all_runtime_text.count("{") == all_runtime_text.count("}"), "Hay llaves desbalanceadas en los recursos estáticos", failures)
    sidebar_start = index_text.find('<aside class="sidebar"')
    sidebar_end = index_text.find("</aside>", sidebar_start)
    update_position = index_text.find('id="update-panel"')
    check(sidebar_start >= 0 and sidebar_start < update_position < sidebar_end, "El control de actualización no está dentro del menú lateral", failures)
    check("update-banner" not in index_text + app_js_text + app_css_text, "Todavía existe el aviso flotante de actualización", failures)
    check("update-dismiss" not in index_text + app_js_text, "Todavía existe el cierre del aviso flotante", failures)
    check("@media (max-width: 1180px)" in app_css_text and "@media (max-width: 940px)" in app_css_text and "@media (max-width: 640px)" in app_css_text, "Faltan adaptaciones responsive del manual", failures)

    for javascript in (WEB_ROOT / "assets/js/app.js", WEB_ROOT / "sw.js"):
        result = subprocess.run(["node", "--check", str(javascript)], capture_output=True, text=True, check=False)
        check(result.returncode == 0, f"JavaScript inválido en {javascript.name}: {result.stderr.strip()}", failures)

    dockerfile_path = WEB_ROOT / "Dockerfile"
    compose_path = WEB_ROOT / "docker-compose.yml"
    nginx_path = WEB_ROOT / "deploy" / "nginx.conf"
    dockerignore_path = WEB_ROOT / ".dockerignore"
    for required in (dockerfile_path, compose_path, nginx_path, dockerignore_path):
        check(required.is_file(), f"Falta el archivo de despliegue {required.relative_to(WEB_ROOT)}", failures)

    dockerfile = dockerfile_path.read_text(encoding="utf-8")
    compose = compose_path.read_text(encoding="utf-8")
    nginx = nginx_path.read_text(encoding="utf-8")
    dockerignore = dockerignore_path.read_text(encoding="utf-8")
    check(dockerfile.startswith("FROM nginx:1.28.3-alpine"), "La imagen Nginx no está fijada a la versión verificada", failures)
    check("EXPOSE 8080" in dockerfile and "/healthz" in dockerfile, "El Dockerfile no define puerto o healthcheck", failures)
    check("ports:" not in compose, "Compose no debe publicar puertos directamente en SHEServer", failures)
    check(re.search(r"(?m)^\s+expose:\s*$", compose) is not None and '"8080"' in compose, "Compose no expone el puerto interno 8080", failures)
    check(re.search(r"(?ms)^networks:\s+proxy:\s+external:\s+true\s*$", compose) is not None, "Compose no usa la red proxy externa", failures)
    check("container_name: she-endevour-manual" in compose, "El nombre del contenedor no coincide con la guía de NPM", failures)
    check("read_only: true" in compose and "no-new-privileges:true" in compose, "Falta el endurecimiento básico del contenedor", failures)
    check("listen 8080;" in nginx and "location = /healthz" in nginx, "Nginx no escucha o no expone healthcheck", failures)
    check("application/manifest+json" in nginx and "location = /sw.js" in nginx, "Nginx no configura correctamente PWA/Service Worker", failures)
    check("Content-Security-Policy" in nginx and "X-Content-Type-Options" in nginx, "Faltan encabezados de seguridad", failures)
    check("!content/**" in dockerignore and "!assets/**" in dockerignore, ".dockerignore excluiría contenido obligatorio", failures)
    check(re.search(r"(?i)(password|secret|api[_-]?key)\s*[:=]\s*[^\s${]+", dockerfile + compose + nginx) is None, "Se detectó un posible secreto en despliegue", failures)

    checks.update(
        {
            "products": catalog["products"],
            "publishedRoutesAndAnchors": "preserved",
            "version": catalog["version"],
            "sourceDocuments": len(source_files),
            "generatedDocuments": len(fragment_files),
            "routes": len(expected_routes),
            "modules": len(catalog["modules"]),
            "headingsAndSearchEntries": len(search_index),
            "tables": generated_tables,
            "mermaidDiagrams": generated_diagrams,
            "taskItems": generated_tasks,
            "internalLinksChecked": internal_links,
            "serviceWorkerPrecacheEntries": generated_report["precacheEntries"],
            "frameworksOrCdns": 0,
            "dockerDeployment": "validated",
            "responsiveUpdateControl": "sidebar-only",
            "failures": failures,
            "status": "passed" if not failures else "failed",
        }
    )
    (WEB_ROOT / "quality-report.json").write_text(
        json.dumps(checks, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n"
    )
    print(json.dumps(checks, ensure_ascii=False, indent=2))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
