# Backend Agent Notes

Follow the repository-level `AGENTS.md`, `PROJECT.md`, and `docs/architecture.md`.

This backend uses a `src` layout with the `norma_search` package. Keep HTTP and CLI entry points thin, and place future business behavior in application services instead of route handlers or Typer commands.
