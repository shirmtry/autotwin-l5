# Delivery log

2026-12-26 · Bootstrap. Empty Windows workspace, Git and GitHub authenticated. Using Python 3.11 through uv, Node 24. Docker CLI unavailable.

2026-12-26 · Recovery. main and origin/main both ffa0a84, public Apache-2.0. No workflow files. Found schema worktree at ea580c2. Ran Draft 2020-12 meta-schema validation plus a minimal AT acceptance and MT rejection smoke test with Python 3.11. All three passed. Full local gate pending.

2026-12-26 · M0 candidate 2868229 combines dc387ae, efd79dd and ca19294 (PRs #1–3). Both local full and --fast commands passed with 57 tests. Full run included Ruff, format, mypy and an empty validated SQLite and JSON build. SQLite integrity check returned ok. The two reference generators, simulator, web and API were SKIPPED because they start at later gates. Installed the repository pre-push hook. Next gate is the AT sedan and initial static deployment.
