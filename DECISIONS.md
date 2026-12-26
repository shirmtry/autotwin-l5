# Architecture decisions

- Git JSON is canonical. Regenerate the SQLite index and static JSON from identical validated inputs.
- Closed, finite reference vehicle inventories are project designs. Completeness is relative to the documented design boundary and cannot establish manufacturability or OEM accuracy.
- A real trim can exist with unknown BOM or harness data. Never substitute the project design for an OEM record.
- Static hosting never requires the optional API server. Simulation code has no vehicle write path.
- 2026-12-26. Supersede the initial CI and Compose notes. Use local checks on Windows, a repository pre-push hook and branch-based Pages publishing. No GitHub Actions workflows, job queries or remote build waits.
