# Static publication

Use a clean checkout of the commit to publish. Install the project dependencies with uv, Node and npm. Keep the simulator and catalogue outputs under the generated site directory. The public app must work without a running API.

```
uv run python deploy/pages.py
uv run python deploy/pages.py --push
```

Each invocation runs the full local gate and collects the production files from `web/dist`. The first form only validates. The second form publishes to `origin/gh-pages` with a normal Git push. It prepares a temporary Git index, leaves your working tree and index in place and includes `.nojekyll` and `autotwin-build.json`. The JSON manifest records the source commit and generated file object IDs. The helper only retires previous managed outputs with matching IDs. If a manual edit or an unmanaged file conflicts, inspect the branch and preserve that work before proceeding.

After the first push, select **Deploy from a branch** in the repository's Pages settings, choose `gh-pages` and `/ (root)`. Open the published site under `/autotwin-l5/`. Check that `autotwin-build.json` reports the expected source commit and inspect a vehicle in the browser. The push alone cannot establish live delivery.

For a local preview run `uv run python deploy/preview.py` and open `http://127.0.0.1:4173/autotwin-l5/`. Use `--port 0` to choose an unused loopback port. To stop the preview press Ctrl+C. If publication is blocked, record the HTTP result and blocker. Keep all checking and building local. Do not start or poll hosted jobs.
