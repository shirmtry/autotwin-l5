# AutoTwin L5 · implementation plan

Simulation only. No vehicle IO. L5 is a research direction. Release requires measured outcomes, transparent gaps and public checks.

| Gate | Deliverable | Run before advancing |
| --- | --- | --- |
| M0 | Existing public Apache-2.0 repository, v1 schema, SQLite builder, uv lock, local gates and pre-push hook | Check recovered schema, negative fixtures, empty SQLite build, full local check |
| M1 | AT sedan with all applicable systems, explorer and Pages | Validate first twin, compile and exercise the public site |
| M2 | Two complete, explicitly bounded reference designs | Regenerate both, audit all declared joints, electrical paths, mass, inventory and coverage |
| M3 | Seven independent make catalogues, ≥3 distinct automatic models each | Verify public sources, provenance and unknown fields, generate per-variant coverage |
| M4 | Sensor-to-control CPU simulator, scenarios and CARLA adapter | Run both twins, publish measured metrics and failure cases |
| M5 | Independent QA, safety case, bilingual setup, API and v1.0 release | Full local check, browser and independent source audit, verify deployed URL and record limitations |

Resume from main ffa0a84 and the existing m0/schema worktree. Keep the first working version of each milestone runnable. Ship the sedan explorer before extending the inventory. For the real catalogues, collect at least three distinct models under each of VinFast, Mazda, Hyundai, Toyota, Kia, Honda and Ford. Require one separate worktree and PR per make. Keep each implementation agent in its own directories and use a separate reviewer.

Run uv run python scripts/check.py --fast during development and the full command without --fast on the integration candidate before every merge and main push. Record date, commit, skipped steps and evidence in STATUS.md. Publish the locally built static files and .nojekyll on gh-pages. Verify via HTTP and browser. Never depend on GitHub Actions, create workflows or wait for remote jobs. Docker is optional.
