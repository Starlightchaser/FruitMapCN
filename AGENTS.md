# FruitMapCN

- Product: desktop web app for seasonal Chinese fruit exploration. Mobile layout is outside the current scope.
- Preserve source materials and stable UID. User-authorized normalization may correct existing master fields in place only after a full backup, retaining old values/reasons in remarks and a local batch change file. Derived curation is rebuildable, never the sole home of manual decisions. Do not invent varieties, flavors, locations or sources.
- The reviewed master controls visibility with 显示 / 待规范 / 不显示. All public queries use the same visibility rule; unclassified names stay stored but hidden. Month numbers derive from labels, including cross-year ranges; storage notes do not remove months.
- Follow docs/DATA-MANAGEMENT.md. Frozen reports, old HTML, raw extraction tabs and profiles are not fallback inputs. Keep explicit UID in the reviewed master; new/split rows receive new IDs.
- Documentation roles: README is the public entry; docs/USER-GUIDE.md owns usage, docs/PRODUCT-ANALYSIS.md owns product decisions, docs/REFERENCE-CASES.md owns external case evidence, and docs/DATA-ENGINEERING.md owns the public engineering case study. Local docs/DATA-PIPELINE.md owns execution steps and docs/DATA-MANAGEMENT.md owns field/command contracts; keep both internal documents and the decision-flow diagram out of staging and source exports.
- Never commit full business databases, workbooks, evidence manifests, backups, reports, old HTML data or conversation logs. The public release allows reviewed source, docs, screenshots and the explicit 24-record data/sample/fruits.sample.json trial exception authorized by the user. Never broaden this to raw-data folders.
- Preserve the original DataV geometry and source metadata. Do not assert public map approval before verification.
- Backend: `cd backend` then `..\.venv\Scripts\python.exe -m pytest -q`. Frontend: `pnpm test`, `pnpm run typecheck`, `pnpm run build` in `frontend`.
- Before release run `python scripts/check_release.py` on the staged tree and validate the source archive. No raw business data is required for public tests; two private-workbook checks may skip.
- Keep README concise; detailed usage, data operations and development instructions live in the reviewed `docs/` files.

- Sample loading targets backend/data/sample.db and must refuse all existing targets; never rewrite the maintainer .env or primary database to enable a trial. Publish no EXE binary: scripts/Build-Launcher.ps1 builds the full-environment-dependent Windows launcher.
