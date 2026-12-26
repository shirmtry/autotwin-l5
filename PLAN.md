# AutoTwin L5 · implementation plan

Simulation only. No vehicle IO. L5 is a research direction. Release requires measured outcomes, transparent gaps and public checks.

| Gate | Deliverable | Run before advancing |
| --- | --- | --- |
| M0 | Apache-2.0 public repository, contracts, Python tooling, CI | Lint, schema meta-validation, negative fixtures, empty SQLite build |
| M1 | AT sedan with all applicable systems, explorer and Pages | Validate first twin, compile and exercise the public site |
| M2 | Two complete, explicitly bounded reference designs | Regenerate both, audit all declared joints, electrical paths, mass, inventory and coverage |
| M3 | Seven independent make catalogues, ≥3 distinct automatic models each | Verify public sources, provenance and unknown fields, generate per-variant coverage |
| M4 | Sensor-to-control CPU simulator, scenarios and CARLA adapter | Run both twins, publish measured metrics and failure cases |
| M5 | QA, safety, docs, API + Compose, release | Full test, build, browser and independent source audit, release only after CI and Pages checks |

Each workstream starts in a separate git worktree and submits a pull request. Merge only after successful checks. Each gate records evidence in STATUS.md. Keep proprietary data out. Track limitations separately.
