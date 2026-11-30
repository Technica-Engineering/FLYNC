# AGENTS.md

## Project Overview

FLYNC (FLexible Yaml-based Network Configuration). Requires **Python 3.12+** and **uv**.

Project language is American English and serial commas are used.

## Quick Start

```bash
uv sync --all-groups --all-extras
```

Prefix commands with `uv run`

### Documentation

Documentation can be found in `docs` and should be updated by every significant change:

* Update Release Notes in `docs/source/release_notes.rst` for significant changes only
* Update the Model Change History in `docs/source/model_change_history.rst` for model changes
* Add a schema migration for every breaking change to the workspace format (see `docs/source/development/schema_migrations.rst`)
* Model development conventions live in `docs/source/development/` (Model Development Guide)


## Source Layout

```
src/flync/            # FLYNC library, models, SDK
src/flync_cli/        # CLI application
src/flync_converter/  # Converter tools
tests/
```

## Error Catalog

Validation findings use globally unique `FLYNC-...` ids raised via `err_minor`/`err_major`/`err_fatal` (raise) or `warn` (don't raise) from `flync.core.utils.exceptions`. Get a number with `flync errors get-next-number`, then run `flync errors sync`.

Full guide: `docs/source/development/error_catalog_workflow.rst`

## Schema Migrations

Every breaking change to the workspace format needs a migration in `src/flync/core/version_migrators/migrations/`.

Full guide: `docs/source/development/schema_migrations.rst`

## Commands

### Quality checks (run before pushing)

```bash
bash scripts/helpers/local_checkers.sh
bash scripts/helpers/local_autoformat.sh
```

### Build docs

```bash
cd docs && make html
```

## Additional information:

| Location | Covers |
|---|---|
| `src/flync/AGENTS.md` | Library-wide conventions: mandatory docstrings, key architecture patterns (applies to `core` + `model`) |
| `src/flync/core/AGENTS.md` | Structure of `flync.core` (base models, annotations, datatypes, utils, validators) |
| `src/flync/model/AGENTS.md` | Domain model packages, some of `FLYNCModel` |
| `src/flync/sdk/AGENTS.md` | Structure of `flync.sdk` (workspace, helpers, context) |
| `src/flync_cli/AGENTS.md` | CLI commands and utils; error catalog maintenance |
| `src/flync_cli/commands/generate_system_uml/AGENTS.md` | UML diagram drawing rules: orthogonal lines, ports, waypoints, how to check a render |
| `src/flync_converter/AGENTS.md` | Converter framework, plugins, TUI/GUI modes |
| `tests/AGENTS.md` | Running tests, writing tests, validate examples |
