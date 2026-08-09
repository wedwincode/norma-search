# norma-search

`norma-search` is a retrieval-first web application for ingesting, structuring, searching, and browsing Russian construction and regulatory documentation.

The first MVP focuses on one problem only:

> Make regulatory documents reliably searchable with exact source provenance.

The system does **not** perform construction project compliance checking yet and does **not** generate regulatory answers with an LLM.

## MVP

The MVP should allow users to:

- download selected documents from `sniprf.ru`;
- preserve the original HTML and related assets locally;
- parse documents into a structured internal representation;
- store documents, versions, sections, paragraphs, tables, formulas, notes, lists, images, and references;
- browse documents with stable anchors and clickable cross-references;
- search by exact document or paragraph reference;
- search lexically with PostgreSQL Full-Text Search;
- search semantically with Yandex embeddings and pgvector;
- combine lexical and semantic results into a hybrid ranked result list;
- inspect debug information showing how each result was found.

The initial quality target is:

```text
50+ ingested documents
50+ curated evaluation queries
Recall@5 >= 90%
```

## Project Status

Milestone 1 repository and infrastructure bootstrap is implemented.

The project currently includes a minimal FastAPI backend, Typer CLI, Alembic setup, PostgreSQL with pgvector infrastructure, and a minimal React/Vite frontend shell. Document downloading, parsing, ingestion, search, embeddings, and document viewing are intentionally not implemented yet.

## Technology Stack

### Backend

- Python
- FastAPI
- Pydantic
- SQLAlchemy 2.x
- Alembic
- PostgreSQL
- PostgreSQL Full-Text Search
- pgvector
- Typer
- `uv`

### Frontend

- React
- TypeScript
- Vite
- Ant Design
- React Router DOM

### Embeddings

- Yandex Cloud embeddings API

Embedding access is abstracted behind a provider interface so it can be replaced later.

### Infrastructure

- Docker
- Docker Compose

The MVP intentionally avoids additional databases or infrastructure such as MongoDB, ChromaDB, Neo4j, Redis, or a message broker unless a concrete requirement appears.

## High-Level Architecture

```text
sniprf.ru
    |
    v
Source Downloader
    |
    v
Local Source Snapshot
    |
    v
SnipRfParser
    |
    v
Structured Document Model
    |
    v
PostgreSQL
    |
    +------------------------+
    |                        |
    v                        v
PostgreSQL FTS          Embedding Pipeline
                             |
                             v
                     Yandex Embeddings
                             |
                             v
                          pgvector
    |                        |
    +-----------+------------+
                |
                v
           Search Service
                |
       +--------+--------+
       |                 |
       v                 v
     REST API           CLI
       |
       v
React Web Application
```

## Core Principles

### Preserve the source

Every downloaded document is stored as an immutable local snapshot containing the original HTML, assets, manifest, checksum, and source metadata.

Parsing happens from the local snapshot and must not require internet access.

### PostgreSQL is the source of truth

The canonical structured representation lives in PostgreSQL.

Markdown, FTS vectors, embedding texts, and embeddings are derived data and must be rebuildable.

### Parse structure, not arbitrary chunks

Documents are modeled using logical regulatory elements such as:

- headings;
- paragraphs and subparagraphs;
- tables;
- formulas;
- notes;
- lists;
- figures/images;
- appendices when detectable.

Artificial embedding segments may be created internally for large elements, but they never replace the canonical logical element.

### Keep retrieval mechanisms separate

Search combines three different mechanisms:

```text
exact reference lookup
+
PostgreSQL FTS
+
semantic search with pgvector
```

Exact references such as:

```text
СП 2.13130.2020
пункт 5.4.3 СП 2.13130.2020
таблица 6.2
```

are handled as structured queries rather than ordinary text search.

Natural-language queries are retrieved through FTS and semantic search, then combined with deterministic rank fusion.

### Keep results traceable

Every search result must map back to a stored document version and exact logical element.

The application must never fabricate document numbers, paragraph numbers, dates, statuses, or source text.

## Source Snapshots

Downloaded regulatory documents are runtime data and are not committed to Git.

Conceptual layout:

```text
data/
  sources/
    sniprf/
      sp-2-13130-2020/
        source.html
        manifest.json
        assets/
          0001.png
          0002.jpg
```

Only small deterministic fixtures required by automated tests may be committed to the repository.

## Search

A normal natural-language query follows this flow:

```text
query
  |
  +--> PostgreSQL FTS
  |
  +--> Yandex query embedding
          |
          v
       pgvector
  |
  v
merge
  |
deduplicate
  |
rank fusion
  |
top results
```

The first implementation should use a deterministic fusion algorithm such as Reciprocal Rank Fusion.

No LLM reranker or generated answer is part of the MVP.

## Document Viewer

The frontend should provide an Obsidian-like linked document experience.

A user should be able to:

- open a complete regulatory document;
- navigate its table of contents;
- jump to a specific paragraph;
- view tables, formulas, notes, lists, and images;
- follow resolved links to other documents or elements;
- open search results directly at their source location.

Conceptual routes:

```text
/documents/{document-id}
/documents/{document-id}#5.4.3
```

## Development

The repository is designed for incremental development with automated validation.

Copy the example environment file if you want local overrides:

```bash
cp .env.example .env
```

Start the development stack:

```bash
make dev
```

This starts:

- PostgreSQL with pgvector on port `5432`;
- the FastAPI backend on port `8000`;
- the Vite frontend on port `5173`.

Run the canonical validation command:

```bash
make check
```

Backend dependencies are managed with `uv` from `backend/pyproject.toml`.

Useful backend commands:

```bash
cd backend
uv run uvicorn norma_search.main:app --reload
uv run alembic upgrade head
uv run norma version
```

Useful frontend commands:

```bash
cd frontend
npm install
npm run dev
```

The backend health endpoint is available at:

```text
GET /api/health
```

`make check` should become the canonical validation command and include formatting, linting, type checking, and the default automated test suite.

Backend tooling:

```text
Ruff
Pyright
pytest
pytest-asyncio
```

Network-dependent tests are separate from the normal test suite.

Unit and integration tests must not call:

- `sniprf.ru`;
- Yandex Cloud;
- paid external APIs.

## Planned CLI

The exact command names may evolve, but the CLI is expected to provide capabilities similar to:

```bash
norma download <url>
norma import <snapshot-path>
norma reparse <document>
norma reindex <document>
norma reindex-embeddings --all
norma resolve-references
norma search "<query>"
```

The CLI and HTTP API must call the same application services rather than implement separate business logic.

## Initial Development Order

1. Repository and infrastructure bootstrap.
2. Local source snapshot format and `SnipRfDownloader`.
3. Structured `SnipRfParser`.
4. PostgreSQL persistence and document versioning.
5. Reference extraction and resolution.
6. Exact lookup and PostgreSQL FTS.
7. Yandex embeddings and pgvector semantic search.
8. Hybrid search and debug mode.
9. Search UI and document viewer.
10. Evaluation dataset and retrieval tuning.

## Documentation

Detailed project scope and product requirements:

[`PROJECT.md`](./PROJECT.md)

Detailed engineering architecture:

[`docs/architecture.md`](./docs/architecture.md)

Agent development instructions will be defined separately in:

```text
AGENTS.md
```

## Repository Language

Repository content is written in English:

- source code;
- identifiers;
- documentation;
- API schemas;
- developer-facing messages.

The end-user interface is Russian.

Russian regulatory terminology and original source content must be preserved accurately.

## Non-Goals for the Initial MVP

The first MVP does not include:

- construction project compliance checking;
- automatic applicability analysis;
- user accounts;
- admin web UI;
- automatic crawling of all regulatory sources;
- scheduled regulatory updates;
- OCR or image understanding;
- LLM-generated answers;
- LLM reranking;
- a dedicated graph database.

These capabilities may be considered after the retrieval foundation reaches the required quality.

## Guiding Principle

```text
preserve the source
    ->
understand the structure
    ->
make retrieval accurate
    ->
make results explainable
    ->
only then add generated interpretation
```

For `norma-search`, retrieval quality, provenance, deterministic processing, and reproducibility take priority over early AI-generated answers.
