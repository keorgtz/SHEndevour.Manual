#!/usr/bin/env python3
"""Genera el manual web estático desde SHEUserManual sin dependencias externas."""

from __future__ import annotations

import hashlib
import html
import json
import re
import shutil
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable
from urllib.parse import unquote

from PIL import Image


WEB_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = WEB_ROOT.parent
SOURCE_ROOT = REPO_ROOT / "SHEUserManual"
PAGES_ROOT = WEB_ROOT / "content" / "pages"
ASSETS_ROOT = WEB_ROOT / "assets"
ICONS_ROOT = ASSETS_ROOT / "icons"

MODULE_LABELS = {
    "00-guia-general": "Guía general",
    "01-inicio-y-navegacion": "Inicio y navegación",
    "02-rack": "Rack",
    "03-disponibilidad": "Disponibilidad",
    "04-reservaciones": "Reservaciones",
    "05-registros-y-caja-recepcion": "Registros y Caja Recepción",
    "06-grupos-de-huespedes": "Grupos de huéspedes",
    "07-cuentas-al-margen": "Cuentas al margen",
    "08-ama-de-llaves": "Ama de llaves",
    "09-mantenimientos": "Mantenimientos",
    "10-gastos": "Gastos",
    "11-auditoria-y-cierre": "Auditoría y cierre",
    "12-facturacion": "Facturación",
    "13-configuracion-y-seguridad": "Configuración y seguridad",
    "14-reportes": "Reportes",
    "15-restaurante": "Restaurante",
    "16-administracion-avanzada": "Administración avanzada",
    "17-referencia": "Referencia",
}

MODULE_ACCENTS = [
    "blue", "indigo", "sky", "cyan", "violet", "teal", "mint", "orange", "green",
    "purple", "gold", "coral", "blue", "indigo", "sky", "orange", "violet", "teal",
]


def slugify(value: str) -> str:
    value = html.unescape(value)
    value = re.sub(r"<[^>]+>", "", value)
    value = unicodedata.normalize("NFKD", value)
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    value = value.lower().strip()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    return value.strip("-") or "seccion"


def normalize_search(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.lower())
    return "".join(ch for ch in value if not unicodedata.combining(ch))


def route_slug(value: str) -> str:
    return slugify(value)


def first_h1(text: str) -> str:
    match = re.search(r"(?m)^#\s+(.+?)\s*$", text)
    return strip_inline_markdown(match.group(1)) if match else "Documento"


def strip_inline_markdown(value: str) -> str:
    value = re.sub(r"!\[([^]]*)\]\([^)]+\)", r"\1", value)
    value = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", value)
    value = re.sub(r"[`*_~]", "", value)
    return html.unescape(value).strip()


def strip_markdown(value: str) -> str:
    value = re.sub(r"```[\s\S]*?```", " ", value)
    value = re.sub(r"(?m)^#{1,6}\s+", "", value)
    value = re.sub(r"(?m)^>\s?", "", value)
    value = re.sub(r"(?m)^\s*(?:[-+*]|\d+\.)\s+", "", value)
    value = re.sub(r"(?m)^\|?\s*:?[-]{3,}:?\s*(?:\|\s*:?[-]{3,}:?\s*)+\|?$", "", value)
    value = value.replace("|", " ")
    value = strip_inline_markdown(value)
    return re.sub(r"\s+", " ", value).strip()


@dataclass
class Heading:
    level: int
    title: str
    anchor: str


@dataclass
class Page:
    source: Path
    route: str
    title: str
    module_id: str | None
    module_title: str
    output_name: str
    headings: list[Heading] = field(default_factory=list)
    plain_text: str = ""
    prev_route: str | None = None
    next_route: str | None = None


class HeadingSlugger:
    def __init__(self) -> None:
        self.counts: dict[str, int] = {}

    def get(self, title: str) -> str:
        base = slugify(strip_inline_markdown(title))
        count = self.counts.get(base, 0)
        self.counts[base] = count + 1
        return base if count == 0 else f"{base}-{count}"


class MarkdownRenderer:
    LIST_RE = re.compile(r"^(\s*)([-+*]|\d+\.)\s+(.+)$")

    def __init__(self, page: Page, source_to_route: dict[Path, str]) -> None:
        self.page = page
        self.source_to_route = source_to_route
        self.slugger = HeadingSlugger()
        self.headings: list[Heading] = []
        self.heading_sections: list[dict] = []
        self.current_section: dict | None = None

    def resolve_link(self, target: str) -> str:
        target = html.unescape(target.strip())
        if re.match(r"^(?:https?://|mailto:|tel:)", target, re.I):
            return target
        if target.startswith("#"):
            anchor = slugify(unquote(target[1:]))
            return self.hash_route(self.page.route, anchor)

        path_part, sep, fragment = target.partition("#")
        decoded = unquote(path_part)
        if decoded.lower().endswith(".md"):
            candidate = (self.page.source.parent / decoded).resolve()
            route = self.source_to_route.get(candidate)
            if route is None:
                return "#"
            return self.hash_route(route, slugify(unquote(fragment)) if sep and fragment else None)
        return target

    @staticmethod
    def hash_route(route: str, anchor: str | None = None) -> str:
        base = "#/" if route == "/" else f"#/{route}"
        return f"{base}?seccion={anchor}" if anchor else base

    def inline(self, value: str) -> str:
        tokens: list[str] = []

        def protect(markup: str) -> str:
            token = f"\x00TOKEN{len(tokens)}\x00"
            tokens.append(markup)
            return token

        def code_repl(match: re.Match) -> str:
            return protect(f"<code>{html.escape(match.group(1))}</code>")

        value = re.sub(r"`([^`]+)`", code_repl, value)

        def link_repl(match: re.Match) -> str:
            label = html.escape(strip_inline_markdown(match.group(1)))
            href = html.escape(self.resolve_link(match.group(2)), quote=True)
            external = bool(re.match(r"^https?://", match.group(2), re.I))
            extra = ' target="_blank" rel="noopener noreferrer"' if external else ""
            return protect(f'<a href="{href}"{extra}>{label}</a>')

        value = re.sub(r"\[([^]]+)\]\(([^)]+)\)", link_repl, value)
        value = html.escape(value, quote=False)
        value = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", value)
        value = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", value)
        value = re.sub(r"~~([^~]+)~~", r"<del>\1</del>", value)
        for index, markup in enumerate(tokens):
            value = value.replace(f"\x00TOKEN{index}\x00", markup)
        return value

    def render(self, markdown_text: str) -> tuple[str, list[Heading], list[dict]]:
        lines = markdown_text.replace("\r\n", "\n").split("\n")
        rendered, _ = self._blocks(lines, 0, len(lines))
        if self.current_section:
            self.heading_sections.append(self.current_section)
        return "\n".join(rendered), self.headings, self.heading_sections

    def _record_text(self, text: str) -> None:
        cleaned = strip_markdown(text)
        if cleaned and self.current_section is not None:
            self.current_section["text"] += " " + cleaned

    @staticmethod
    def _table_separator(line: str) -> bool:
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell or "") for cell in cells)

    def _is_block_start(self, lines: list[str], index: int, end: int) -> bool:
        line = lines[index]
        if not line.strip():
            return True
        if re.match(r"^#{1,6}\s+", line) or line.startswith("```") or line.startswith(">"):
            return True
        if self.LIST_RE.match(line):
            return True
        if index + 1 < end and "|" in line and self._table_separator(lines[index + 1]):
            return True
        return False

    def _blocks(self, lines: list[str], start: int, end: int) -> tuple[list[str], int]:
        out: list[str] = []
        i = start
        while i < end:
            line = lines[i]
            if not line.strip():
                i += 1
                continue

            heading_match = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)
            if heading_match:
                level = len(heading_match.group(1))
                raw_title = heading_match.group(2)
                title = strip_inline_markdown(raw_title)
                anchor = self.slugger.get(raw_title)
                heading = Heading(level, title, anchor)
                self.headings.append(heading)
                if self.current_section:
                    self.heading_sections.append(self.current_section)
                self.current_section = {"level": level, "title": title, "anchor": anchor, "text": ""}
                permalink = self.hash_route(self.page.route, anchor)
                out.append(
                    f'<h{level} id="{anchor}" data-toc-level="{level}">'
                    f'{self.inline(raw_title)}<a class="heading-anchor" href="{permalink}" '
                    f'aria-label="Enlace a {html.escape(title)}">#</a></h{level}>'
                )
                i += 1
                continue

            if line.startswith("```"):
                language = line[3:].strip().lower()
                code_lines: list[str] = []
                i += 1
                while i < end and not lines[i].startswith("```"):
                    code_lines.append(lines[i])
                    i += 1
                i += 1 if i < end else 0
                code = "\n".join(code_lines)
                if language == "mermaid":
                    out.append(self._render_mermaid(code))
                else:
                    class_name = f' class="language-{html.escape(language)}"' if language else ""
                    out.append(f"<pre><code{class_name}>{html.escape(code)}</code></pre>")
                self._record_text(code)
                continue

            if line.startswith(">"):
                quote_lines: list[str] = []
                while i < end and (lines[i].startswith(">") or not lines[i].strip()):
                    quote_lines.append(re.sub(r"^>\s?", "", lines[i]))
                    i += 1
                quote_html, _ = self._blocks(quote_lines, 0, len(quote_lines))
                quote_text = "\n".join(quote_lines)
                callout = "warning" if re.search(r"importante|advertencia|precauci", quote_text, re.I) else "info"
                out.append(f'<aside class="callout callout-{callout}">{"".join(quote_html)}</aside>')
                self._record_text(quote_text)
                continue

            if i + 1 < end and "|" in line and self._table_separator(lines[i + 1]):
                table_html, i = self._render_table(lines, i, end)
                out.append(table_html)
                continue

            list_match = self.LIST_RE.match(line)
            if list_match:
                list_html, i = self._render_list(lines, i, end, len(list_match.group(1)))
                out.append(list_html)
                continue

            paragraph_lines = [line.strip()]
            i += 1
            while i < end and not self._is_block_start(lines, i, end):
                paragraph_lines.append(lines[i].strip())
                i += 1
            raw_paragraph = " ".join(paragraph_lines)
            content = self.inline(raw_paragraph)
            if re.match(r"^(?:\*\*)?Ruta(?:\s+general)?(?:\*\*)?\s*:", raw_paragraph, re.I):
                out.append(f'<div class="route-card"><span class="route-label">Ruta</span><p>{content}</p></div>')
            else:
                out.append(f"<p>{content}</p>")
            self._record_text(raw_paragraph)
        return out, i

    def _render_table(self, lines: list[str], start: int, end: int) -> tuple[str, int]:
        header = [cell.strip() for cell in lines[start].strip().strip("|").split("|")]
        rows: list[list[str]] = []
        i = start + 2
        while i < end and "|" in lines[i] and lines[i].strip().startswith("|"):
            rows.append([cell.strip() for cell in lines[i].strip().strip("|").split("|")])
            i += 1
        thead = "".join(f"<th scope=\"col\">{self.inline(cell)}</th>" for cell in header)
        body_parts: list[str] = []
        for row in rows:
            padded = row + [""] * max(0, len(header) - len(row))
            body_parts.append("<tr>" + "".join(f"<td>{self.inline(cell)}</td>" for cell in padded[: len(header)]) + "</tr>")
        raw = " ".join(header + [cell for row in rows for cell in row])
        self._record_text(raw)
        return (
            '<div class="table-scroll" tabindex="0" role="region" aria-label="Tabla desplazable">'
            f'<table><thead><tr>{thead}</tr></thead><tbody>{"".join(body_parts)}</tbody></table></div>',
            i,
        )

    def _render_list(self, lines: list[str], start: int, end: int, base_indent: int) -> tuple[str, int]:
        first = self.LIST_RE.match(lines[start])
        assert first
        ordered = first.group(2)[0].isdigit()
        tag = "ol" if ordered else "ul"
        list_class = "steps" if ordered and base_indent == 0 else "list"
        items: list[str] = []
        i = start
        while i < end:
            match = self.LIST_RE.match(lines[i])
            if not match:
                break
            indent = len(match.group(1).replace("\t", "    "))
            marker_ordered = match.group(2)[0].isdigit()
            if indent < base_indent or (indent == base_indent and marker_ordered != ordered):
                break
            if indent > base_indent:
                if items:
                    nested, i = self._render_list(lines, i, end, indent)
                    items[-1] = items[-1][:-5] + nested + "</li>"
                    continue
                break

            content = match.group(3).strip()
            task_match = re.match(r"^\[([ xX])\]\s+(.+)$", content)
            if task_match:
                checked = task_match.group(1).lower() == "x"
                state = "checked" if checked else ""
                content_html = (
                    f'<span class="task-box {state}" aria-hidden="true"></span>'
                    f'<span>{self.inline(task_match.group(2))}</span>'
                )
            else:
                content_html = self.inline(content)
            self._record_text(content)
            items.append(f"<li>{content_html}</li>")
            i += 1

            while i < end:
                next_match = self.LIST_RE.match(lines[i])
                if next_match:
                    next_indent = len(next_match.group(1).replace("\t", "    "))
                    if next_indent > base_indent:
                        nested, i = self._render_list(lines, i, end, next_indent)
                        items[-1] = items[-1][:-5] + nested + "</li>"
                    break
                if not lines[i].strip():
                    i += 1
                    break
                leading = len(lines[i]) - len(lines[i].lstrip())
                if leading > base_indent:
                    extra = lines[i].strip()
                    items[-1] = items[-1][:-5] + f"<br>{self.inline(extra)}</li>"
                    self._record_text(extra)
                    i += 1
                    continue
                break
        return f'<{tag} class="{list_class}">{"".join(items)}</{tag}>', i

    def _render_mermaid(self, code: str) -> str:
        nodes: dict[str, tuple[str, str]] = {"[*]": ("Inicio/fin", "terminal")}
        edges: list[tuple[str, str, str]] = []
        lines = [line.strip() for line in code.splitlines() if line.strip()]
        kind = lines[0] if lines else "Diagrama"

        node_pattern = re.compile(
            r'([A-Za-z0-9_]+)\s*(?:\["([^"\]]+)"\]|\[([^\]]+)\]|\{([^}]+)\})'
        )
        for raw in lines[1:]:
            for match in node_pattern.finditer(raw):
                label = next((group for group in match.groups()[1:] if group is not None), match.group(1))
                shape = "decision" if match.group(4) is not None else "step"
                nodes[match.group(1)] = (label.strip('"'), shape)

        for raw in lines[1:]:
            state_match = re.match(r"(\[\*\]|[A-Za-z0-9_]+)\s*-->\s*(\[\*\]|[A-Za-z0-9_]+)(?:\s*:\s*(.+))?$", raw)
            if state_match:
                edges.append((state_match.group(1), state_match.group(3) or "", state_match.group(2)))
                continue
            labeled = re.match(
                r"([A-Za-z0-9_]+)(?:\s*(?:\[[^]]+\]|\{[^}]+\}))?\s*"
                r"(?:--\s*([^\-]+?)\s*-->|-->\|([^|]+)\|)\s*"
                r"([A-Za-z0-9_]+)",
                raw,
            )
            if labeled:
                edges.append((labeled.group(1), (labeled.group(2) or labeled.group(3) or "").strip(), labeled.group(4)))
                continue
            simple = re.match(
                r"([A-Za-z0-9_]+)(?:\s*(?:\[[^]]+\]|\{[^}]+\}))?\s*-->\s*([A-Za-z0-9_]+)", raw
            )
            if simple:
                edges.append((simple.group(1), "", simple.group(2)))

        def node_label(identifier: str) -> tuple[str, str]:
            return nodes.get(identifier, (identifier, "step"))

        edge_items: list[str] = []
        for source, relation, target in edges:
            source_label, source_shape = node_label(source)
            target_label, target_shape = node_label(target)
            relation_html = f'<span class="diagram-relation">{html.escape(relation)}</span>' if relation else ""
            edge_items.append(
                '<li class="diagram-edge">'
                f'<span class="diagram-node {source_shape}">{html.escape(source_label)}</span>'
                f'<span class="diagram-arrow" aria-hidden="true">→</span>{relation_html}'
                f'<span class="diagram-node {target_shape}">{html.escape(target_label)}</span>'
                "</li>"
            )
        fallback = f"<pre><code>{html.escape(code)}</code></pre>" if not edge_items else ""
        accessible = strip_markdown(code)
        return (
            f'<figure class="process-diagram" aria-label="{html.escape(accessible, quote=True)}">'
            f'<figcaption>Flujo del procedimiento</figcaption><ol>{"".join(edge_items)}</ol>{fallback}</figure>'
        )


def module_id_for(path: Path) -> str | None:
    if path.parent == SOURCE_ROOT:
        return None
    return route_slug(path.relative_to(SOURCE_ROOT).parts[0])


def route_for(path: Path) -> str:
    relative = path.relative_to(SOURCE_ROOT)
    if relative == Path("README.md"):
        return "/"
    module = route_slug(relative.parts[0])
    if path.name.lower() == "readme.md":
        return module
    return f"{module}/{route_slug(path.stem)}"


def output_name_for(route: str) -> str:
    return "home.html" if route == "/" else route.replace("/", "--") + ".html"


def ordered_markdown_files() -> tuple[list[Path], list[dict]]:
    root_readme = SOURCE_ROOT / "README.md"
    modules: list[dict] = []
    ordered = [root_readme]

    active_dirs = [
        directory for directory in SOURCE_ROOT.iterdir()
        if directory.is_dir() and any(directory.glob("*.md"))
    ]
    active_dirs.sort(key=lambda item: item.name.lower())

    for index, directory in enumerate(active_dirs):
        readme = directory / "README.md"
        if not readme.exists():
            raise RuntimeError(f"Falta README en {directory}")
        readme_text = readme.read_text(encoding="utf-8")
        linked: list[Path] = []
        for match in re.finditer(r"\[[^]]+\]\(([^)#]+\.md)(?:#[^)]+)?\)", readme_text, re.I):
            candidate = (directory / unquote(match.group(1))).resolve()
            if candidate.exists() and candidate.parent == directory.resolve() and candidate not in linked:
                linked.append(candidate)
        remaining = sorted(
            [path for path in directory.glob("*.md") if path != readme and path.resolve() not in linked],
            key=lambda item: item.name.lower(),
        )
        module_files = [readme] + linked + remaining
        ordered.extend(module_files)
        module_id = route_slug(directory.name)
        modules.append({
            "id": module_id,
            "number": directory.name.split("-", 1)[0],
            "title": MODULE_LABELS.get(module_id, first_h1(readme_text)),
            "route": module_id,
            "accent": MODULE_ACCENTS[index % len(MODULE_ACCENTS)],
            "files": module_files,
        })
    return ordered, modules


def build_pages(files: list[Path]) -> list[Page]:
    pages: list[Page] = []
    for source in files:
        text = source.read_text(encoding="utf-8")
        module_id = module_id_for(source)
        module_title = MODULE_LABELS.get(module_id or "", "Manual de usuario")
        route = route_for(source)
        pages.append(Page(source, route, first_h1(text), module_id, module_title, output_name_for(route)))
    for index, page in enumerate(pages):
        page.prev_route = pages[index - 1].route if index > 0 else None
        page.next_route = pages[index + 1].route if index + 1 < len(pages) else None
    return pages


def make_icons() -> None:
    ICONS_ROOT.mkdir(parents=True, exist_ok=True)
    source_white = Image.open(REPO_ROOT / "SHEndevour" / "Assets" / "SHEIconWhite.png").convert("RGBA")
    source_black = Image.open(REPO_ROOT / "SHEndevour" / "Assets" / "SHEIconBlack.png").convert("RGBA")

    def trimmed(image: Image.Image) -> Image.Image:
        alpha = image.getchannel("A")
        bbox = alpha.getbbox()
        return image.crop(bbox) if bbox else image

    white = trimmed(source_white)
    black = trimmed(source_black)

    def compose(size: int, logo: Image.Image, ratio: float, background: tuple[int, int, int, int]) -> Image.Image:
        canvas = Image.new("RGBA", (size, size), background)
        limit = int(size * ratio)
        copy = logo.copy()
        copy.thumbnail((limit, limit), Image.Resampling.LANCZOS)
        canvas.alpha_composite(copy, ((size - copy.width) // 2, (size - copy.height) // 2))
        return canvas

    for size, name in [(32, "favicon-32.png"), (180, "apple-touch-icon-180.png"), (192, "icon-192.png"), (512, "icon-512.png")]:
        compose(size, white, 0.70, (30, 144, 255, 255)).save(ICONS_ROOT / name, optimize=True)
    for size, name in [(192, "maskable-192.png"), (512, "maskable-512.png")]:
        compose(size, white, 0.58, (30, 144, 255, 255)).save(ICONS_ROOT / name, optimize=True)
    compose(96, black, 0.80, (255, 255, 255, 0)).save(ICONS_ROOT / "brand-black.png", optimize=True)


def content_hash(files: list[Path]) -> str:
    digest = hashlib.sha256()
    for path in files:
        digest.update(path.relative_to(REPO_ROOT).as_posix().encode())
        digest.update(path.read_bytes())
    for relative in ["index.html", "offline.html", "assets/css/app.css", "assets/js/app.js"]:
        path = WEB_ROOT / relative
        if path.exists():
            digest.update(relative.encode())
            digest.update(path.read_bytes())
    return digest.hexdigest()[:12]


def manifest(version: str) -> dict:
    return {
        "id": "./",
        "name": "Manual de usuario de EndevourPMS",
        "short_name": "Endevour Manual",
        "description": "Manual operativo completo de EndevourPMS, disponible también sin conexión.",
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
            {"name": "Rack", "short_name": "Rack", "url": "./#/02-rack", "icons": [{"src": "assets/icons/icon-192.png", "sizes": "192x192"}]},
            {"name": "Reservaciones", "short_name": "Reservas", "url": "./#/04-reservaciones", "icons": [{"src": "assets/icons/icon-192.png", "sizes": "192x192"}]},
            {"name": "Caja Recepción", "short_name": "Caja", "url": "./#/05-registros-y-caja-recepcion", "icons": [{"src": "assets/icons/icon-192.png", "sizes": "192x192"}]},
            {"name": "Referencia", "short_name": "Referencia", "url": "./#/17-referencia", "icons": [{"src": "assets/icons/icon-192.png", "sizes": "192x192"}]},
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


def main() -> None:
    if not SOURCE_ROOT.exists():
        raise SystemExit(f"No existe {SOURCE_ROOT}")
    PAGES_ROOT.mkdir(parents=True, exist_ok=True)
    ASSETS_ROOT.mkdir(parents=True, exist_ok=True)
    for old_page in PAGES_ROOT.glob("*.html"):
        old_page.unlink()

    ordered_files, module_specs = ordered_markdown_files()
    pages = build_pages(ordered_files)
    source_to_route = {page.source.resolve(): page.route for page in pages}
    page_by_source = {page.source.resolve(): page for page in pages}
    page_by_route = {page.route: page for page in pages}
    search_entries: list[dict] = []

    for page in pages:
        markdown_text = page.source.read_text(encoding="utf-8")
        renderer = MarkdownRenderer(page, source_to_route)
        body, headings, sections = renderer.render(markdown_text)
        page.headings = headings
        page.plain_text = strip_markdown(markdown_text)
        fragment = (
            f'<article class="manual-article" data-route="{html.escape(page.route)}">'
            f'<div class="article-kicker">{html.escape(page.module_title)}</div>{body}</article>'
        )
        (PAGES_ROOT / page.output_name).write_text(fragment, encoding="utf-8", newline="\n")

        page_excerpt = page.plain_text[:280]
        search_entries.append({
            "route": page.route,
            "module": page.module_id or "inicio",
            "moduleTitle": page.module_title,
            "title": page.title,
            "heading": "",
            "anchor": "",
            "excerpt": page_excerpt,
            "text": normalize_search(page.plain_text),
        })
        for section in sections:
            if section["level"] == 1:
                continue
            section_text = re.sub(r"\s+", " ", section["text"]).strip()
            search_entries.append({
                "route": page.route,
                "module": page.module_id or "inicio",
                "moduleTitle": page.module_title,
                "title": page.title,
                "heading": section["title"],
                "anchor": section["anchor"],
                "excerpt": section_text[:280] or page_excerpt,
                "text": normalize_search(f"{section['title']} {section_text}"),
            })

    version = content_hash(ordered_files)
    modules_json: list[dict] = []
    for spec in module_specs:
        module_pages = [page_by_source[path.resolve()] for path in spec["files"]]
        modules_json.append({
            "id": spec["id"],
            "number": spec["number"],
            "title": spec["title"],
            "route": spec["route"],
            "accent": spec["accent"],
            "pages": [{"route": page.route, "title": page.title} for page in module_pages],
        })

    catalog_pages = {}
    for page in pages:
        catalog_pages[page.route] = {
            "route": page.route,
            "title": page.title,
            "module": page.module_id,
            "moduleTitle": page.module_title,
            "content": f"content/pages/{page.output_name}",
            "headings": [heading.__dict__ for heading in page.headings if heading.level in (2, 3)],
            "prev": page.prev_route,
            "next": page.next_route,
        }

    catalog = {
        "version": version,
        "generatedFrom": "SHEUserManual",
        "documentCount": len(pages),
        "moduleCount": len(modules_json),
        "modules": modules_json,
        "pages": catalog_pages,
    }
    (WEB_ROOT / "content").mkdir(exist_ok=True)
    (WEB_ROOT / "content" / "catalog.json").write_text(
        json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n"
    )
    (WEB_ROOT / "content" / "search-index.json").write_text(
        json.dumps(search_entries, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n"
    )
    (ASSETS_ROOT / "version.json").write_text(
        json.dumps({"version": version, "documents": len(pages)}, ensure_ascii=False, indent=2),
        encoding="utf-8", newline="\n",
    )

    make_icons()
    (WEB_ROOT / "manifest.webmanifest").write_text(
        json.dumps(manifest(version), ensure_ascii=False, indent=2), encoding="utf-8", newline="\n"
    )

    precache = [
        "./", "index.html", "offline.html", "manifest.webmanifest",
        "assets/css/app.css", "assets/js/app.js", "assets/version.json",
        "assets/icons/favicon-32.png", "assets/icons/apple-touch-icon-180.png",
        "assets/icons/icon-192.png", "assets/icons/icon-512.png",
        "assets/icons/maskable-192.png", "assets/icons/maskable-512.png",
        "assets/icons/brand-black.png", "content/catalog.json", "content/search-index.json",
    ] + [f"content/pages/{page.output_name}" for page in pages]
    if (ASSETS_ROOT / "og.png").exists():
        precache.append("assets/og.png")
    make_service_worker(version, precache)

    report = {
        "version": version,
        "sourceDocuments": len(ordered_files),
        "generatedDocuments": len(pages),
        "uniqueRoutes": len(page_by_route),
        "modules": len(modules_json),
        "searchEntries": len(search_entries),
        "headings": sum(len(page.headings) for page in pages),
        "tables": sum(
            sum(
                1
                for index, line in enumerate(lines[:-1])
                if "|" in line and MarkdownRenderer._table_separator(lines[index + 1])
            )
            for lines in (
                path.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
                for path in ordered_files
            )
        ),
        "mermaidBlocks": sum(path.read_text(encoding="utf-8").count("```mermaid") for path in ordered_files),
        "sourceLinks": sum(len(re.findall(r"\[[^]]+\]\([^)]+\)", path.read_text(encoding="utf-8"))) for path in ordered_files),
        "precacheEntries": len(precache),
    }
    (WEB_ROOT / "validation-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
