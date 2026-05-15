# Contributing

This project is moving from MVP toward an enterprise-grade Vehicle Management System. Contributions should preserve business correctness, operational safety, and integration readiness across the FastAPI backend, React web app, Flutter mobile app, PostgreSQL database, and future ERP integrations.

## Engineering Standards

- Follow the code commenting standard in [docs/engineering/commenting-standard.md](docs/engineering/commenting-standard.md).
- Use architecture decision records for large technical decisions. Start from [docs/adr/0000-template.md](docs/adr/0000-template.md).
- Keep comments, tests, API contracts, and documentation updated in the same change as behavior changes.
- Treat misleading comments as bugs.
- Avoid committing generated dependencies, local environments, secrets, build output, or Python cache files.

## Pull Request Review Expectations

Reviewers should reject changes that contain:

- Vague TODOs such as `TODO: fix later`.
- Comments that only repeat obvious code.
- Integration mappings without field ownership, unit, timezone, or enum translation notes.
- Service-layer critical workflows without docstrings or business-rule comments.
- Retry, cache, websocket, concurrency, or transaction logic without comments explaining the safety model.
- Stale comments that contradict the code.

## TODO Format

All TODO comments in source code must use this format:

```text
TODO(VMS-123, owner: platform): Short action-oriented summary.
```

Use a real ticket/reference and a real owning team or person. Explain the reason and risk when the TODO is not obvious from the single-line summary.

Run the TODO checker before review:

```powershell
.\scripts\check-todo-comments.ps1
```

If local PowerShell policy blocks script execution, run:

```powershell
powershell.exe -ExecutionPolicy Bypass -File .\scripts\check-todo-comments.ps1
```
