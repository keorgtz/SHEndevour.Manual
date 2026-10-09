# Shared instructions for Claude Code and Codex — WebManual

Before working, read maintenance/README.md and maintenance/coverage.json. If the parent Endevour repository is available, also follow its root instructions and complete AI/AGENTS.md (identical to AI/CLAUDE.md).

- Update this manual only. Treat PMS, POS, shared application code, versions, manifests and changelogs as read-only during documentation tasks.
- Run tools/check_updates.py --check first; read only pending entries and changed source files plus necessary dependencies. Review shared PMS screens for POS. Missing changelog evidence or same-version changes must not be silently acknowledged.
- Canonical content is sources/pages/*.html and sources/catalog.json. Generated content/pages, catalog/search/version/manifest/service worker must be rebuilt with tools/build_manual.py.
- Preserve public routes and heading anchors, product navigation/search, static relative URLs, MeridianUI and offline operation. Keep advanced administration out of public content. Document only implemented public behavior and clearly identify application features that are still unavailable.
- Record independent coveredVersion/reviewedOn and evidence in maintenance/. Advance a product checkpoint only after its changes are reviewed and the manual passes validation; builds never auto-advance it. Keep dated review receipts.
- Run tools/validate_manual.py and tools/test_check_updates.py, verify product isolation and desktop/mobile UI, and compare application fingerprints before/after.
- Apply rule changes identically to AGENTS.md and CLAUDE.md here and to AI/AGENTS.md and AI/CLAUDE.md in the parent when applicable. Use the parent's shared .claude/memory and daily HTML summary rather than separate memories when working there.
- Reply in Spanish and start each user-facing reply with KEOR. Do not execute migrations or database commands. Do not commit or deploy unless the user requests it.
