"""Read-only PMS/POS checkpoint comparison; never acknowledge changes automatically."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from xml.etree import ElementTree

WEB_ROOT = Path(__file__).resolve().parents[1]
IGNORED = {"bin", "obj", ".git", ".vs", "node_modules", "__pycache__"}
SOURCE_EXTENSIONS = {".cs", ".xaml", ".csproj", ".repx"}


def version_parts(value):
    parts = value.split(".")
    if len(parts) != 4 or not all(part.isdigit() for part in parts):
        raise ValueError(f"Expected a four-component product version: {value}")
    return tuple(map(int, parts))


def entry_hash(entry):
    return hashlib.sha256(json.dumps(entry, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def observe(repo, product):
    project = repo / product["project"]
    version = ElementTree.parse(project).getroot().findtext(".//Version")
    app_text = (project.parent / "App.xaml.cs").read_text(encoding="utf-8-sig")
    match = re.search(r'CurrentVersion\s*=\s*"([\d.]+)"', app_text)
    if match is None or version != match[1]:
        raise ValueError(f"csproj/App version mismatch in {product['project']}")
    version_parts(version)
    entries = {}
    for path in sorted((repo / product["changelogDirectory"]).glob("*.json")):
        for entry in json.loads(path.read_text(encoding="utf-8-sig")):
            version_parts(entry["Version"])
            key = path.name + ":" + entry["Version"]
            if key in entries: raise ValueError(f"Duplicate changelog entry: {key}")
            entries[key] = {"hash": entry_hash(entry), "version": entry["Version"], "title": entry["Titulo"]}
    if not entries: raise ValueError(f"No changelog entries in {product['changelogDirectory']}")
    fingerprints = {}
    for folder in product["sourceRoots"]:
        root = repo / folder
        if not root.is_dir(): raise ValueError(f"Missing source root: {folder}")
        for path in sorted(root.rglob("*")):
            if (path.is_file() and path.suffix in SOURCE_EXTENSIONS
                    and not path.name.endswith("_wpftmp.csproj")
                    and not IGNORED.intersection(path.relative_to(root).parts)):
                fingerprints[path.relative_to(repo).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return {"version": version, "entries": entries, "sourceFingerprints": fingerprints}


def compare(product, observed):
    baseline = product["changelogEntries"]
    current = observed["entries"]
    pending = []
    covered = version_parts(product["coveredVersion"])
    for key, entry in current.items():
        old = baseline.get(key)
        if old is None or old["hash"] != entry["hash"]:
            kind = "new-version" if old is None and version_parts(entry["version"]) > covered else "added-history" if old is None else "edited-entry"
            pending.append({"kind": kind, "entry": key, **entry})
    pending += [{"kind": "removed-entry", "entry": key, **entry} for key, entry in baseline.items() if key not in current]
    if observed["version"] != product["coveredVersion"]:
        pending.append({"kind": "application-version", "installedSourceVersion": observed["version"], "coveredVersion": product["coveredVersion"]})
    old_files = product["sourceFingerprints"]
    files = observed["sourceFingerprints"]
    changed = [key for key in sorted(old_files.keys() | files.keys()) if old_files.get(key) != files.get(key)]
    if changed:
        pending.append({"kind": "source-changes", "files": changed,
                        "instruction": "Read only these files and related changelog entries; review shared PMS screens used by POS. Record the documentation impact even if the version did not change."})
    return pending


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=WEB_ROOT.parent)
    parser.add_argument("--snapshot", action="store_true", help="Print observed metadata for an explicitly reviewed checkpoint; does not write any file.")
    parser.add_argument("--check", action="store_true", help="Exit 1 if changes need review; errors exit 2.")
    args = parser.parse_args()
    try:
        coverage = json.loads((WEB_ROOT / "maintenance/coverage.json").read_text(encoding="utf-8"))
        results = {}
        for key, product in coverage["products"].items():
            observed = observe(args.repo.resolve(), product)
            results[key] = observed if args.snapshot else {"coveredVersion": product["coveredVersion"], "currentVersion": observed["version"], "pending": compare(product, observed)}
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return 1 if args.check and not args.snapshot and any(p["pending"] for p in results.values()) else 0
    except (OSError, ValueError, KeyError, ElementTree.ParseError) as error:
        print(json.dumps({"error": str(error)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
