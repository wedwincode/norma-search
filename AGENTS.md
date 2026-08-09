# AGENTS.md

## Purpose

This file defines repository-wide instructions for coding agents working on `norma-search`.

Read this file together with:

- `PROJECT.md` for product scope and MVP boundaries;
- `docs/architecture.md` for architectural decisions and component boundaries;
- `README.md` for repository overview and developer entry points.

If a task conflicts with these documents, do not silently choose a new architecture. Prefer the existing documented design unless the task explicitly requires changing it.

---

## Project Summary

`norma-search` is a retrieval-first web application for ingesting, structuring, searching, and browsing Russian construction and regulatory documentation.

The first MVP focuses on:

- downloading selected documents from `sniprf.ru`;
- preserving local source snapshots;
- parsing documents into structured regulatory elements;
- storing canonical structured data in PostgreSQL;
- browsing linked regulatory documents;
- exact reference lookup;
- PostgreSQL Full-Text Search;
- semantic search using Yandex embeddings and pgvector;
- deterministic hybrid retrieval;
- inspectable search debugging.

The MVP does not include:

- construction project compliance checking;
- automatic applicability analysis;
- LLM-generated regulatory answers;
- LLM reranking;
- user accounts;
- admin web UI;
- automatic crawling of all sources;
- a dedicated graph database.

Do not expand scope unless explicitly requested.

---

## Tech Stack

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

### Testing and Validation

- pytest
- pytest-asyncio
- Ruff
- Pyright

### External Services

- Yandex Cloud embeddings API

External providers must be accessed through application interfaces so they can be replaced and mocked.

---

## Repository Language

Use English for:

- code;
- identifiers;
- comments;
- documentation;
- API schemas;
- developer-facing errors and logs.

The end-user UI is Russian.

Preserve Russian regulatory terminology and original source text exactly where it is source data.

---

## Core Architectural Rules

### PostgreSQL Is the Runtime Source of Truth

PostgreSQL stores the canonical structured representation of imported regulatory documents.

Canonical data includes:

- logical documents;
- document versions;
- validity/status metadata;
- document elements;
- tables;
- assets;
- references;
- parser metadata;
- source provenance.

The following are derived data and must be rebuildable:

- Markdown;
- `tsvector` values;
- embedding texts;
- embeddings;
- search indexes.

Do not make Markdown, pgvector rows, or filesystem exports the only source of structured document information.

---

## Preserve Original Sources

Downloaded source snapshots are operational data.

For each document, preserve:

- original HTML;
- downloaded assets;
- source URL;
- download timestamp;
- checksum;
- source adapter identifier;
- manifest metadata.

Do not destructively rewrite `source.html`.

Parsing must operate on local snapshots.

A parser must not require internet access.

Reparsing must not redownload the document.

---

## Keep Downloading and Parsing Separate

The intended flow is:

```text
remote source
    ->
downloader
    ->
local source snapshot
    ->
source-specific parser
    ->
structured document
```

Downloader code must not contain document-structure parsing logic.

Parser code must not perform network requests.

---

## Use Source-Specific Parsers

The first source-specific components are:

```text
SnipRfDownloader
SnipRfParser
```

Do not implement a generic universal HTML parser unless explicitly requested.

Future sources should plug into common interfaces while keeping their own parsing rules.

---

## Domain Boundaries

Keep the following concerns separate:

1. source acquisition;
2. source snapshot storage;
3. parsing;
4. canonical persistence;
5. reference extraction;
6. reference resolution;
7. full-text indexing;
8. embedding generation;
9. semantic indexing;
10. search orchestration;
11. Markdown rendering;
12. HTTP API;
13. CLI;
14. frontend presentation.

Do not put parsing, search, or business logic inside FastAPI route handlers.

Do not put business logic inside CLI commands.

API and CLI layers should call application services.

---

## Dependency Direction

Prefer:

```text
API / CLI
    ->
Application Services
    ->
Domain Models and Interfaces
    ->
Infrastructure Implementations
```

Domain code must not depend directly on:

- FastAPI;
- Typer;
- SQLAlchemy;
- pgvector;
- Yandex-specific SDK or HTTP code;
- React.

Infrastructure implementations may depend on domain/application interfaces.

---

## Document Model

The canonical model represents a regulatory document as an ordered hierarchy.

Initial element types include:

- heading;
- paragraph;
- table;
- formula;
- note;
- list;
- figure/image;
- appendix when detectable.

Use logical regulatory elements as canonical entities.

Do not model the canonical document as arbitrary fixed-size token chunks.

Large elements may have multiple internal embedding segments, but the logical element remains the source-visible entity.

---

## Document Hierarchy

Document elements should support:

- `parent_id`;
- stable identifier;
- element type;
- number;
- title;
- text;
- source order;
- source provenance;
- metadata;
- relationships to assets;
- relationships to references.

Preserve source ordering independently of hierarchy.

Do not assume element numbers are globally unique.

---

## Documents and Versions

Document identity and document version are separate concepts.

Preserve when available:

- document type;
- document number;
- year;
- normalized code;
- title;
- source revision;
- effective date;
- expiration date;
- source status;
- normalized status.

Normalized status initially supports:

```text
ACTIVE
EXPIRED
UNKNOWN
```

Always preserve the original source status separately.

Do not invent dates or statuses when the source is ambiguous.

---

## Parser Versioning

Every parsed version must record:

- parser name;
- parser version.

Parser output must be deterministic for the same:

```text
source snapshot + parser version
```

Do not use:

- network calls;
- LLM calls;
- current-time-dependent behavior;

inside parser logic unless an explicit input provides the required value.

---

## Tables

Tables are first-class document elements.

Preserve when available:

- original HTML;
- caption;
- source position;
- structured rows and cells;
- merged-cell information;
- surrounding document context.

Prefer structured JSONB rows/cells over using Markdown as canonical table storage.

Tables may be indexed semantically.

Do not silently flatten or discard table structure.

---

## Images and Figures

Images and figures are source material.

Store them locally with the source snapshot.

Preserve:

- original URL;
- local path;
- source position;
- MIME type;
- checksum when practical;
- association with nearby logical elements.

Do not attempt image understanding or OCR in the MVP.

If the system cannot determine whether an image is essential to a paragraph, preserve and expose it rather than discarding it.

---

## Formulas

Preserve formulas in their original available representation.

If the source provides text, HTML, MathML, or LaTeX-like content, preserve it.

If the formula is an image:

- preserve the image;
- associate it with the formula element;
- render it later;
- do not OCR or reinterpret it.

Never approximate mathematical content.

---

## References

References are explicit structured relationships.

Detect and preserve references such as:

- document references;
- paragraph references;
- section references;
- table references;
- appendix references.

Always preserve the original reference text.

Reference extraction and reference resolution are separate responsibilities.

If a target does not exist yet, store an unresolved reference.

When a new document is imported, existing unresolved references should be resolvable later.

Do not falsely resolve ambiguous references.

Use statuses such as:

```text
RESOLVED
UNRESOLVED
AMBIGUOUS
```

when appropriate.

---

## No Dedicated Graph Database

Regulatory references form a graph conceptually.

Store graph edges relationally in PostgreSQL.

Do not introduce Neo4j or another graph database unless a future task demonstrates a concrete need that PostgreSQL cannot reasonably satisfy.

---

## Search Architecture

The MVP has three retrieval paths:

1. exact structured lookup;
2. PostgreSQL Full-Text Search;
3. semantic search through pgvector.

Keep them independently testable.

---

## Exact Reference Lookup

Queries such as:

```text
СП 2.13130.2020
пункт 5.4.3 СП 2.13130.2020
таблица 6.2 СП ...
```

must be parsed as structured references where possible.

Do not rely on FTS or embeddings for exact document identifiers.

An exact document match must outrank incidental textual mentions of the same identifier in unrelated documents.

---

## PostgreSQL Full-Text Search

Use PostgreSQL FTS for lexical retrieval.

Do not implement full-text search as:

```text
LIKE '%query%'
```

over all document text.

Use:

- `tsvector`;
- `tsquery`;
- a GIN index;
- ranking.

Search vectors may combine weighted content such as:

- document title;
- section titles;
- element title;
- paragraph text.

Do not hard-code ranking weights without tests or evaluation evidence.

---

## Semantic Search

Semantic search uses embeddings.

The initial provider is Yandex Cloud.

Provider access must be hidden behind an interface conceptually similar to:

```text
EmbeddingProvider
```

Semantic vector storage/search must be hidden behind:

```text
SemanticSearchIndex
```

Initial implementation:

```text
PgVectorSemanticSearchIndex
```

Application code must not depend directly on pgvector-specific implementation details.

---

## Embedding Input

For a paragraph or similar element, embedding text should include useful deterministic context such as:

```text
document code
document title
section title
subsection title
element number
original element text
```

Do not modify the user-visible original text.

Embedding text is derived data and must be rebuildable.

---

## Embedding Segments

If a logical element is too large for the selected embedding model:

- split it into deterministic internal embedding segments;
- preserve segment order;
- avoid crossing logical element boundaries;
- keep all segments linked to the same source element.

Search results must deduplicate segments back to the canonical logical element.

Do not expose internal segment boundaries as regulatory paragraph boundaries.

---

## Hybrid Search

For ordinary natural-language queries:

```text
FTS candidates
+
semantic candidates
    ->
merge
    ->
deduplicate
    ->
deterministic rank fusion
    ->
top results
```

The first fusion algorithm should be simple and inspectable, such as Reciprocal Rank Fusion.

Do not directly compare raw FTS scores and vector distances as if they were on the same scale.

Do not introduce an LLM reranker in the MVP unless explicitly requested.

---

## Search Filters

Initial filters should support structured metadata such as:

- document type;
- year;
- normalized status;
- document ID;
- document version ID;
- validity at a given date.

Push filters into retrieval queries where practical instead of retrieving everything and filtering afterward.

---

## Search Result Identity

A normal search result should represent a canonical logical document element.

Typically this is a paragraph or subparagraph.

A result should preserve:

- document identifier;
- document title;
- document version;
- validity/status;
- section path;
- element number;
- source text;
- relevant assets;
- source URL;
- internal viewer target.

Do not return embedding segments directly to end users.

---

## Search Debugging

Search behavior must remain inspectable.

Debug output may include:

- parsed exact reference;
- FTS rank;
- FTS score;
- semantic rank;
- vector distance/similarity;
- embedding segment ID;
- fusion rank;
- fusion score;
- retrieval mechanisms that contributed to the result.

Do not remove debug visibility merely to simplify implementation.

---

## No Generative LLM in the MVP Search Path

The MVP may call an embedding model.

It must not generate the final regulatory answer with an LLM.

Current intended flow:

```text
query
    ->
retrieval
    ->
ranked source results
```

Not:

```text
query
    ->
retrieval
    ->
LLM
    ->
generated regulatory answer
```

Future generated answers must consume retrieved source results rather than bypassing retrieval and relying on model memory.

---

## Markdown

Markdown is a generated representation.

The allowed direction is:

```text
structured database
    ->
Markdown renderer
    ->
Markdown
```

Do not use:

```text
HTML -> Markdown -> database
```

as the canonical parsing flow.

The parser must create a structured document model directly.

---

## CLI

The CLI uses Typer.

CLI commands should orchestrate application services.

Expected capabilities include:

```text
norma download <url>
norma import <snapshot-path>
norma reparse <document>
norma reindex <document>
norma reindex-embeddings --all
norma resolve-references
norma search "<query>"
```

Exact command names may evolve.

Do not duplicate application logic inside Typer command functions.

---

## HTTP API

FastAPI route handlers must remain thin.

They may:

- validate input;
- resolve dependencies;
- call one or more application services;
- map errors;
- serialize response schemas.

They must not:

- parse regulatory HTML;
- construct vector queries directly;
- call Yandex directly;
- implement rank fusion directly;
- perform reference extraction directly.

Use explicit Pydantic request and response models.

Do not return SQLAlchemy ORM objects directly from API endpoints.

---

## Frontend

Use:

- React;
- TypeScript;
- Vite;
- Ant Design;
- React Router DOM.

Do not add Redux or another global state library without a concrete need.

Keep API access separate from presentation components.

The initial frontend should support:

- search;
- filters;
- ranked results;
- optional debug information;
- document viewer;
- table of contents;
- anchors;
- tables;
- formulas;
- notes;
- lists;
- images;
- resolved reference navigation.

The UI is Russian.

---

## Document Viewer

The viewer should behave like a linked document browser.

Support:

- full document rendering;
- stable anchors;
- direct navigation to logical elements;
- clickable resolved references;
- table of contents;
- source assets.

Do not render raw untrusted source HTML directly.

Render structured document data.

If original table HTML is used, sanitize it or derive safe rendering from structured table data.

---

## Security

Downloaded HTML and assets are untrusted input.

Do not:

- execute scripts from downloaded HTML;
- trust remote filenames;
- allow path traversal;
- inject unsanitized raw HTML into the frontend;
- execute downloaded files;
- log secrets.

Validate asset paths and filenames.

Use controlled local storage paths.

---

## Configuration and Secrets

Configuration must come from typed application settings and environment variables.

Never commit:

- API keys;
- IAM tokens;
- passwords;
- private credentials.

Use `.env.example` for variable names and safe examples.

---

## Database Changes

Use SQLAlchemy 2.x and Alembic.

All schema changes require Alembic migrations.

Do not modify an existing migration that may already have been applied.

Create a new migration.

Keep migrations focused and reversible where practical.

Do not introduce database schema changes unrelated to the requested task.

---

## Transactions

Keep database transactions short.

Do not keep a transaction open while calling:

- Yandex;
- remote websites;
- slow external services.

For external embedding calls:

1. load required pending data;
2. call the external provider;
3. open a short transaction;
4. persist results;
5. commit.

---

## Idempotency

Important operations should be retry-safe.

Examples:

- downloading an unchanged URL;
- resolving references;
- building FTS;
- rebuilding embeddings;
- reindexing a document.

Repeated indexing must not create duplicate semantic records.

---

## Ingestion Failure Behavior

A later-stage failure must not destroy successful earlier work.

Example:

```text
download        success
parse           success
persist         success
FTS             success
embeddings      failed
```

The document must remain available for exact and lexical search.

Embedding generation can be retried later.

If parsing fails, preserve the downloaded snapshot for debugging.

---

## Reparse Behavior

Reparse must:

1. use the existing source snapshot;
2. run the current parser;
3. validate parsed output;
4. replace derived canonical parsed data safely;
5. rebuild references;
6. rebuild FTS;
7. mark embeddings stale;
8. allow embeddings to be regenerated separately.

Do not redownload during reparse.

Do not overwrite unrelated document versions.

---

## Reindex Behavior

Changing the embedding model must not require reparsing.

Changing FTS logic must not require redownloading.

Derived indexes must have explicit rebuild paths.

---

## Testing Philosophy

Use test-driven development whenever behavior can reasonably be specified with automated tests.

For new behavior:

1. inspect the relevant existing implementation and tests;
2. identify the smallest required behavior;
3. add or update a test describing that behavior;
4. confirm the new test fails for the expected reason when practical;
5. implement the minimum change needed;
6. run relevant tests;
7. refactor while keeping tests passing;
8. run the canonical validation command before completion.

For bug fixes, add a regression test whenever practical.

Do not change tests only to make an incorrect implementation pass.

If the intended product behavior changed, update tests explicitly and explain why.

---

## Unit Tests

Unit tests must not require:

- internet access;
- `sniprf.ru`;
- Yandex Cloud;
- paid external APIs;
- real user credentials.

Use deterministic fixtures and fake adapters.

Good unit-test targets include:

- reference parsing;
- query parsing;
- URL validation;
- DOM extraction;
- status normalization;
- embedding text generation;
- RRF;
- deduplication;
- source path validation.

---

## Integration Tests

Integration tests may use local PostgreSQL with pgvector.

They should cover important boundaries such as:

- migrations;
- persistence;
- FTS;
- vector search;
- filters;
- reference resolution;
- transactional reparse;
- idempotent indexing.

Use disposable test databases or containerized services.

---

## Network Tests

Real network checks belong in a separate suite.

Examples:

- live `sniprf.ru` download;
- live Yandex embedding request.

Network tests must never be part of the default validation suite.

They must run only when explicitly requested.

---

## Parser Fixtures

Small deterministic source fixtures may be committed under test fixtures.

Use them to cover cases such as:

- basic document;
- nested headings;
- paragraph numbering;
- table;
- image;
- formula;
- note;
- list;
- internal reference;
- external reference;
- validity/status metadata.

Do not commit a full regulatory corpus.

Real downloaded regulatory documents belong in runtime storage only.

---

## Validation

The repository should expose one canonical validation command.

Preferred top-level command:

```text
make check
```

It should eventually include:

```text
ruff format --check
ruff check
pyright
pytest
```

Run the relevant subset during development, but run the complete canonical validation command before considering a task complete when practical.

If integration tests require Docker, ensure the required service is available before running them.

Do not run network tests as part of `make check`.

---

## Formatting and Style

Prefer straightforward code over clever abstractions.

Use type annotations consistently.

Keep functions and classes focused.

Use domain-specific names.

Avoid generic names such as:

```text
Manager
Helper
Utils
Processor
```

when a more precise responsibility can be named.

Do not create abstractions before there are at least clear architectural reasons for them.

Do create interfaces at known external/replacement boundaries such as:

- `EmbeddingProvider`;
- `SemanticSearchIndex`;
- `DocumentParser`;
- `SourceDownloader`;
- lexical search boundary where useful.

---

## Dependency Policy

Before adding a production dependency:

1. check whether the standard library or existing dependencies solve the problem;
2. verify the dependency is actively maintained and appropriate;
3. avoid introducing large frameworks for small tasks;
4. keep AI framework usage minimal unless it provides demonstrated value.

Do not introduce LangChain, LlamaIndex, Spring-like orchestration layers, or similar frameworks merely for calling embeddings or implementing retrieval.

The retrieval pipeline should remain explicit and inspectable.

---

## Scope Discipline

Prefer small scoped changes.

Do not refactor unrelated modules while implementing a focused task.

Do not rename broad parts of the repository without a concrete requirement.

Do not add future-facing infrastructure before a current requirement needs it.

Examples of infrastructure that is currently unnecessary:

- Redis;
- Kafka/RabbitMQ;
- Celery;
- Neo4j;
- MongoDB;
- Kubernetes;
- separate vector database;
- generic workflow engines.

---

## Documentation Updates

Update documentation when a task changes:

- architectural boundaries;
- public API behavior;
- database model;
- CLI behavior;
- development commands;
- major assumptions.

Use:

- `PROJECT.md` for product scope;
- `docs/architecture.md` for architecture;
- `README.md` for developer entry-point information;
- `AGENTS.md` for durable agent workflow rules.

Do not duplicate large sections unnecessarily.

---

## Search Evaluation

The future search evaluation dataset will contain at least:

- query;
- expected document;
- expected logical element.

Primary MVP target:

```text
Recall@5 >= 0.90
```

on at least 50 curated queries over at least 50 ingested documents.

When this dataset exists, retrieval changes must be evaluated against it.

Do not optimize search ranking only by checking one or two hand-picked examples.

---

## Git and Runtime Data

Do not commit real downloaded normative documents.

Runtime source storage belongs under a Git-ignored data directory such as:

```text
data/sources/
```

Only minimal test fixtures belong in Git.

Do not commit generated secrets, runtime database files, or large downloaded assets.

---

## Before Starting a Task

Before modifying code:

1. read the task carefully;
2. inspect `PROJECT.md` if product scope is relevant;
3. inspect `docs/architecture.md` if architecture is relevant;
4. inspect existing implementation;
5. inspect existing tests;
6. identify the smallest coherent change;
7. determine how the behavior will be validated.

Do not start by writing large amounts of code before understanding the existing repository.

---

## When Planning Is Required

For tasks spanning multiple modules or requiring schema/API changes:

1. produce a short implementation plan;
2. identify affected modules;
3. identify migrations;
4. identify test strategy;
5. identify compatibility or rebuild implications.

Do not implement a large architectural change without first understanding its impact on:

- source snapshots;
- canonical data;
- derived indexes;
- references;
- search;
- API contracts.

---

## Definition of Done

A task is complete when all applicable conditions are satisfied:

- requested behavior is implemented;
- implementation follows documented architecture;
- relevant automated tests exist;
- bug fixes include regression tests when practical;
- relevant tests pass;
- formatting passes;
- linting passes;
- type checking passes;
- database migrations exist when required;
- migrations were not rewritten incorrectly;
- no unrelated files were changed;
- external services are mocked in default tests;
- source provenance is preserved;
- derived data remains rebuildable;
- documentation is updated when required;
- known limitations are stated clearly.

Do not claim completion if relevant validation is failing.

If a required check cannot be run, state exactly which check was not run and why.

---

## Completion Report

At the end of an implementation task, report briefly:

1. what changed;
2. tests added or updated;
3. validation commands executed;
4. any migrations created;
5. known limitations or follow-up work.

Do not provide a long narrative unless requested.

---

## Priority Rule

When making tradeoffs, use this priority order:

```text
source preservation
    ->
correct structure
    ->
traceability
    ->
deterministic behavior
    ->
testability
    ->
search quality
    ->
performance optimization
    ->
convenience
```

For this project, a result that is slightly slower but explainable and traceable is preferred over a faster opaque implementation.

---

## Final Constraint

`norma-search` deals with normative source material.

Never fabricate or infer regulatory facts that are not present in stored source data.

The MVP is a retrieval system first.

Build a system that can explain exactly where a result came from before making it more autonomous.
