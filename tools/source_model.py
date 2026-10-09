"""Read the manual's local HTML sources without altering markup or anchor IDs."""
from __future__ import annotations

import json
import re
import unicodedata
from html.parser import HTMLParser
from pathlib import Path

WEB_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = WEB_ROOT / "sources"


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.lower())
    return re.sub(r"\s+", " ", "".join(c for c in value if not unicodedata.combining(c))).strip()


class SourceDocument(HTMLParser):
    def __init__(self, markup: str):
        super().__init__(convert_charrefs=True)
        self.headings = []
        self.sections = []
        self.text_parts = []
        self.heading = None
        self.skip_depth = 0
        self.tables = self.diagrams = self.tasks = 0
        self.feed(markup)
        self.plain_text = re.sub(r"\s+", " ", " ".join(self.text_parts)).strip()
        self.title = next((h["title"] for h in self.headings if h["level"] == 1), "")

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = (attrs.get("class") or "").split()
        if tag == "a" and "heading-anchor" in classes:
            self.skip_depth += 1
        if re.fullmatch(r"h[1-6]", tag):
            self.heading = {"level": int(tag[1]), "title": "", "anchor": attrs.get("id", "")}
        if tag == "table": self.tables += 1
        if tag == "figure" and "process-diagram" in classes: self.diagrams += 1
        if tag == "span" and "task-box" in classes: self.tasks += 1
        if tag in {"p", "li", "td", "th", "br"}: self.text_parts.append(" ")

    def handle_data(self, value):
        if self.skip_depth: return
        self.text_parts.append(value)
        if self.heading is not None:
            self.heading["title"] += value
        elif self.sections:
            self.sections[-1]["text"] += " " + value

    def handle_endtag(self, tag):
        if tag == "a" and self.skip_depth: self.skip_depth -= 1
        if re.fullmatch(r"h[1-6]", tag) and self.heading is not None:
            self.heading["title"] = re.sub(r"\s+", " ", self.heading["title"]).strip()
            self.headings.append(self.heading)
            self.sections.append({**self.heading, "text": ""})
            self.heading = None


def load_sources():
    manifest = json.loads((SOURCE_ROOT / "catalog.json").read_text(encoding="utf-8"))
    documents = {}
    for route, page in manifest["pages"].items():
        source = (SOURCE_ROOT / page["source"]).resolve()
        if not source.is_relative_to(SOURCE_ROOT.resolve()) or source.suffix != ".html":
            raise ValueError(f"Invalid local source: {page['source']}")
        markup = source.read_text(encoding="utf-8")
        doc = SourceDocument(markup)
        if not doc.title or doc.title != page["title"]:
            raise ValueError(f"Source title/catalog mismatch: {route}")
        if f'data-route="{route}"' not in markup:
            raise ValueError(f"Source route/catalog mismatch: {route}")
        documents[route] = (source, markup, doc)
    if {p.resolve() for p in (SOURCE_ROOT / "pages").glob("*.html")} != {d[0] for d in documents.values()}:
        raise ValueError("Source catalog contains missing or unregistered pages")
    return manifest, documents
