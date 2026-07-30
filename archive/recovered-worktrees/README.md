# Recovered Ivy Worktrees

These directories are source-complete snapshots recovered from orphaned Git
worktrees after their shared `C:\ivy\.git` directory was no longer available.
The original files were copied without porting or rewriting their implementation.

## Snapshots

- `alexandria-neuron-map-workbench/` comes from
  `C:\ivy-worktrees\alexandria-neuron-map-workbench`.
- `d-acca-dd-acca-librarian-supercharge/` comes from
  `C:\ivy-worktrees\d-acca-dd-acca-librarian-supercharge`.

Each snapshot has its original root `README.md`. The later
`d-acca-dd-acca-librarian-supercharge` snapshot includes the most complete
Alexandria admission, context-memory, MCP, plugin, evaluation, and test code.

## Exclusions

Only files that are unsafe, machine-specific, or reproducible were omitted:

- broken `.git` worktree links and Git metadata
- secrets and local environment files
- dependency environments and caches
- Rust `target/` and other build products
- runtime logs, PID files, temporary files, and generated `out/` trees
- generated autotuning run output and machine-specific binaries

Dependency manifests, lockfiles, source, tests, schemas, fixtures, documentation,
plugins, and required static assets are retained so dependencies and build output
can be recreated on another device.
