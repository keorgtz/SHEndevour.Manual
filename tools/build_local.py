"""Deterministic catalog, search and offline generation from local HTML sources."""
import hashlib
import json
from pathlib import Path

from source_model import WEB_ROOT, SOURCE_ROOT, load_sources, normalize


def build(manifest_factory, worker_factory):
    manifest, documents = load_sources()
    coverage = json.loads((WEB_ROOT / "maintenance/coverage.json").read_text(encoding="utf-8"))
    products = {key: {"name": value["name"], "coveredVersion": value["coveredVersion"],
                       "reviewedOn": value["reviewedOn"], "homeRoute": key}
                for key, value in coverage["products"].items()}
    digest = hashlib.sha256()
    inputs = [SOURCE_ROOT / "catalog.json", WEB_ROOT / "maintenance/coverage.json"]
    inputs += [document[0] for document in documents.values()]
    inputs += [WEB_ROOT / name for name in ("index.html", "offline.html", "assets/css/app.css", "assets/js/app.js")]
    inputs += sorted((WEB_ROOT / "tools").glob("*.py"))
    for path in sorted(inputs):
        digest.update(path.relative_to(WEB_ROOT).as_posix().encode())
        digest.update(path.read_bytes())
    version = digest.hexdigest()[:12]
    pages, search = {}, []
    routes = list(documents)
    for index, (route, (source, markup, doc)) in enumerate(documents.items()):
        metadata = manifest["pages"][route]
        filename = "home.html" if route == "/" else route.replace("/", "--") + ".html"
        pages[route] = {key: metadata[key] for key in ("route", "title", "module", "moduleTitle", "product")}
        pages[route].update(content="content/pages/" + filename,
                            headings=[h for h in doc.headings if h["level"] in (2, 3)],
                            prev=routes[index - 1] if index else None,
                            next=routes[index + 1] if index + 1 < len(routes) else None)
        common = {key: metadata[key] for key in ("route", "title", "moduleTitle", "product")}
        common["module"] = metadata["module"] or "inicio"
        search.append({**common, "heading": "", "anchor": "", "excerpt": doc.plain_text[:280], "text": normalize(doc.plain_text)})
        for section in doc.sections:
            if section["level"] == 1: continue
            text = " ".join(section["text"].split())
            search.append({**common, "heading": section["title"], "anchor": section["anchor"],
                           "excerpt": text[:280] or doc.plain_text[:280], "text": normalize(section["title"] + " " + text)})
    catalog = {"version": version, "generatedFrom": "sources/catalog.json", "products": products,
               "documentCount": len(pages), "moduleCount": len(manifest["modules"]), "modules": manifest["modules"], "pages": pages}
    # Validate the entire source set before replacing any generated document.
    for key in products:
        if key not in pages or pages[key]["product"] != key:
            raise ValueError(f"Missing product home: {key}")
    for module in catalog["modules"]:
        for page in module["pages"]:
            if page["route"] not in pages: raise ValueError(f"Unknown module page: {page['route']}")
            if pages[page["route"]]["product"] != module["product"]: raise ValueError("Mixed product module")

    def write_json(name, data, compact=False):
        (WEB_ROOT / name).write_text(json.dumps(data, ensure_ascii=False, indent=None if compact else 2) + "\n", encoding="utf-8", newline="\n")

    output = WEB_ROOT / "content/pages"
    output.mkdir(parents=True, exist_ok=True)
    for route, (_, markup, _) in documents.items():
        (WEB_ROOT / pages[route]["content"]).write_text(markup, encoding="utf-8", newline="\n")
    # Only obsolete generated fragments in this exact directory may be removed.
    expected = {Path(p["content"]).name for p in pages.values()}
    for path in output.glob("*.html"):
        if path.name not in expected: path.unlink()
    write_json("content/catalog.json", catalog)
    write_json("content/search-index.json", search, True)
    write_json("assets/version.json", {"version": version, "documents": len(pages), "products": products})
    write_json("manifest.webmanifest", manifest_factory(version))
    precache = ["./", "index.html", "offline.html", "manifest.webmanifest", "assets/css/app.css", "assets/js/app.js",
                "assets/version.json", "content/catalog.json", "content/search-index.json"]
    precache += [p.relative_to(WEB_ROOT).as_posix() for p in sorted((WEB_ROOT / "assets/icons").glob("*.png"))]
    precache += [p["content"] for p in pages.values()]
    if (WEB_ROOT / "assets/og.png").exists(): precache.append("assets/og.png")
    worker_factory(version, precache)
    report = {"version": version, "sourceDocuments": len(documents), "generatedDocuments": len(pages),
              "uniqueRoutes": len(pages), "modules": len(catalog["modules"]), "searchEntries": len(search),
              "headings": sum(len(d[2].headings) for d in documents.values()),
              "tables": sum(d[2].tables for d in documents.values()),
              "mermaidBlocks": sum(d[2].diagrams for d in documents.values()),
              "taskItems": sum(d[2].tasks for d in documents.values()), "precacheEntries": len(precache)}
    write_json("validation-report.json", report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
