# norma-search

## 1. Project Overview

`norma-search` is a web application for ingesting, structuring, searching, and browsing Russian construction and regulatory documentation.

The first product milestone is focused exclusively on reliable regulatory document search.

The system must allow a user to:

- ingest selected regulatory documents from supported sources;
- preserve the original downloaded source and its assets locally;
- parse documents into a structured internal representation;
- browse documents with preserved sections, paragraphs, tables, formulas, lists, notes, and images;
- follow references between documents and document elements;
- search by document identifier, paragraph identifier, keywords, and semantic meaning;
- receive ranked source fragments with precise provenance;
- understand how each search result was retrieved.

The first supported source is `sniprf.ru`.

The project is intentionally designed so that source acquisition, parsing, indexing, search, and presentation are independent concerns.

---

## 2. MVP Goal

The MVP is considered successful when:

- at least 50 regulatory documents have been ingested;
- a curated evaluation dataset contains at least 50 search queries;
- for at least 90% of evaluation queries, the expected relevant paragraph appears in the top 5 search results.

The MVP does not attempt to automatically determine whether an architectural or construction project complies with regulations.

It also does not generate natural-language regulatory answers with an LLM.

The goal of the MVP is to build a reliable, inspectable retrieval foundation first.

---

## 3. Product Scope

### 3.1 In Scope

The MVP includes:

- manual document acquisition from explicitly provided URLs;
- support for `sniprf.ru`;
- local source snapshots;
- source-specific HTML parsing;
- structured persistence in PostgreSQL;
- document metadata and validity information;
- distinction between document types such as:
  - СП;
  - СНиП;
  - ГОСТ;
  - other supported regulatory document types;
- document hierarchy;
- paragraphs and subparagraphs;
- headings and subheadings;
- tables;
- formulas;
- notes;
- lists;
- images;
- references between documents;
- references within a document;
- unresolved reference tracking;
- PostgreSQL full-text search;
- semantic search using embeddings;
- pgvector for vector storage and similarity search;
- Yandex embeddings as the initial embedding provider;
- exact reference lookup;
- hybrid retrieval;
- search filters;
- search debugging information;
- document browsing;
- CLI-based ingestion and maintenance;
- a Russian-language web UI.

### 3.2 Out of Scope for the MVP

The following are explicitly not part of the initial MVP:

- automatic construction project compliance checking;
- automatic applicability analysis for a building or project;
- project profiles;
- user accounts;
- authentication;
- saved searches;
- personal workspaces;
- admin web UI;
- automatic crawling of all documents on `sniprf.ru`;
- scheduled source updates;
- automatic monitoring of regulatory changes;
- OCR for formulas stored as images;
- image understanding;
- LLM-generated answers;
- LLM-based reranking;
- graph databases;
- MongoDB;
- Redis unless a demonstrated requirement appears;
- arbitrary universal HTML parsing across unrelated websites.

These capabilities may be added later without changing the core data model unnecessarily.

---

## 4. Technology Stack

### Backend

- Python
- FastAPI
- Pydantic
- SQLAlchemy 2.x
- Alembic
- PostgreSQL
- pgvector
- PostgreSQL Full-Text Search
- `uv` for Python package and environment management
- Typer for CLI commands

The project may use the latest stable Python version supported by the selected dependencies.

### Frontend

- React
- TypeScript
- Vite
- Ant Design
- React Router DOM

The frontend must not introduce Redux or another global state library unless a concrete requirement justifies it.

### Embeddings

Initial provider:

- Yandex Cloud embeddings API

Embedding provider access must be abstracted behind an application interface so that the implementation can later be replaced.

### Infrastructure

Local development must be containerized with Docker Compose.

The initial environment should require only PostgreSQL with pgvector in addition to the backend and frontend applications.

---

## 5. Core Architectural Principles

### 5.1 PostgreSQL Is the Source of Truth

PostgreSQL is the canonical structured representation of parsed regulatory documents.

The database stores:

- documents;
- document versions;
- metadata;
- document hierarchy;
- paragraphs;
- headings;
- tables;
- formulas;
- notes;
- lists;
- image metadata;
- references;
- source provenance;
- parser metadata;
- search metadata.

Markdown is a derived representation.

Search indexes are derived representations.

Embeddings are derived representations.

All derived representations must be rebuildable from the structured database and preserved source snapshots.

### 5.2 Original Sources Must Be Preserved

Downloaded source content must never be destructively transformed.

For each downloaded document, the system preserves:

- original HTML;
- original downloaded assets;
- source URL;
- download timestamp;
- checksum;
- source adapter identifier;
- source metadata.

Parsing operates on the local snapshot rather than repeatedly requesting the remote website.

### 5.3 Acquisition and Parsing Are Independent

The system must treat these as separate stages:

```text
remote source
    |
    v
downloader
    |
    v
local source snapshot
    |
    v
source-specific parser
    |
    v
structured document
```

A parser must not require internet access.

A document can be reparsed repeatedly without downloading it again.

### 5.4 Source-Specific Parsers

Parsing logic is implemented per source.

The first parser is conceptually:

```text
SnipRfParser
```

The system should not attempt to implement a universal HTML parser for arbitrary regulatory websites in the first version.

Future sources may provide their own parser implementations.

### 5.5 Search Mechanisms Are Independent

The search system combines multiple retrieval mechanisms:

- exact reference lookup;
- PostgreSQL Full-Text Search;
- semantic search through pgvector.

Each mechanism solves a different class of queries.

The application must preserve this separation instead of implementing a single opaque search algorithm.

---

## 6. Source Snapshot Format

Each downloaded regulatory document has its own local directory.

Conceptual structure:

```text
data/
  sources/
    sniprf/
      sp-2-13130-2020/
        source.html
        manifest.json
        assets/
          image-001.png
          image-002.jpg
```

`manifest.json` should contain at least:

- original URL;
- normalized source identifier;
- source adapter name;
- download timestamp;
- content checksum;
- source document identifier when available;
- downloaded asset information.

The exact schema will be defined in the architecture documentation.

Real regulatory documents must not be committed to Git.

Only small fixtures explicitly intended for deterministic automated testing may be stored in the repository.

---

## 7. Document Model

The system must represent a regulatory document structurally rather than as one large block of text.

A document may contain the following element types:

- heading;
- paragraph;
- table;
- formula;
- note;
- list;
- figure or image;
- appendix when detectable.

Elements belong to a hierarchy.

Conceptually:

```text
Document
  Section
    Subsection
      Paragraph
      Paragraph
      Table
      Note
```

Elements must preserve document order.

The model must support:

- parent-child relationships;
- stable element identifiers;
- element numbering;
- titles;
- text;
- source order;
- source provenance;
- links to associated assets;
- references to other elements and documents.

Search must not depend on arbitrary fixed-size chunks as the primary content model.

The primary searchable entity is normally a regulatory element such as a paragraph or subparagraph.

---

## 8. Document Versions and Validity

The system must distinguish document identity from document version.

A document may have:

- multiple versions;
- an effective date;
- an expiration date;
- a source-specific status;
- a normalized application status.

The application should support normalized states such as:

- `ACTIVE`;
- `EXPIRED`;
- `UNKNOWN`.

The original source status and source dates must also be preserved.

Source information must never be discarded merely because it has been normalized.

A document identifier alone must not be assumed to uniquely identify its contents across time.

---

## 9. Parser Versioning

Every parsed result must record:

- parser name;
- parser version.

This allows the system to determine which documents were processed using an older parser implementation.

A document must be reparsable from the stored source snapshot without remote access.

Reparsing must replace derived structured data and indexes in a controlled way without redownloading the original source.

---

## 10. Tables

Tables are first-class document elements.

The system should preserve:

- original HTML where available;
- table position;
- caption or title when available;
- structured rows and cells;
- relationships to surrounding document elements.

Structured table content should be stored in a form suitable for future row-level search and extraction.

Tables may participate in semantic search.

The embedding representation of a table may include:

- document context;
- table caption;
- column headers;
- textual row content.

Search results should normally remain centered on the relevant regulatory paragraph or logical section, while associated table information can be attached when useful.

A future version may retrieve only the relevant row or subset of a table.

---

## 11. Images and Figures

Images are important source material and must not be discarded.

Downloaded images are stored locally with the source snapshot.

The database stores their metadata and position within the document.

When possible, images should be associated with the nearest logical document element while still preserving their independent source position.

The MVP does not attempt to interpret image content.

If an image appears near or inside a relevant paragraph, it should remain available to the user because the system cannot reliably determine whether the image is necessary to interpret the requirement.

---

## 12. Formulas

Formulas are first-class elements when they can be detected.

The system preserves the original available representation.

If a formula is represented textually or structurally, that representation should be stored.

If a formula is only available as an image:

- the image is preserved;
- the formula is displayed to the user;
- OCR or mathematical interpretation is not required in the MVP.

Formula conversion must not invent or approximate mathematical content.

---

## 13. References

References are explicit structured relationships.

The system should detect and store references such as:

- another regulatory document;
- another paragraph;
- another section;
- a table;
- an appendix.

Examples:

```text
СП 4.13130.2013
пункт 5.4.3
таблица 6.2
приложение А
```

### 13.1 External References

If a referenced document already exists in the database, the reference is resolved to its identifier.

If it does not yet exist, the system stores an unresolved reference containing the normalized target representation.

When new documents are imported, unresolved references can be resolved later.

### 13.2 Internal References

References inside the same document should be resolved when possible.

The document viewer should eventually support navigation directly to the referenced element.

### 13.3 Reference Graph

References form a graph conceptually, but the MVP stores them relationally in PostgreSQL.

A dedicated graph database is not required.

Graph-specific storage may only be introduced if future user-facing requirements demonstrate a need for complex graph traversal that cannot be handled reasonably by PostgreSQL.

---

## 14. Semantic Representation

Semantic search uses embeddings stored through pgvector.

The application must expose semantic indexing through an abstraction conceptually similar to:

```text
SemanticSearchIndex
```

Application and domain code must not depend directly on pgvector-specific implementation details.

This allows the semantic index implementation to be replaced later if necessary.

### 14.1 Embedding Input

For a paragraph, the embedding input should contain useful context, for example:

```text
document title
document identifier
section title
subsection title
paragraph number
paragraph text
```

The user-facing source text remains unchanged.

Context is added only to improve retrieval quality.

### 14.2 Large Elements

If a single logical element is too large for the embedding model, it may be split into internal embedding segments.

Several embedding segments may point to the same document element.

Search results must deduplicate such segments back to the original logical element before being shown to the user.

The internal segmentation must not alter the canonical document structure.

---

## 15. Search

The MVP supports three major retrieval paths.

### 15.1 Exact Reference Lookup

Used for structured queries such as:

```text
СП 2.13130.2020
СНиП ...
ГОСТ ...
пункт 5.4.3 СП ...
таблица 6.2 СП ...
```

These queries should be parsed and resolved against structured metadata.

If a user searches for a document identifier, the document itself should rank above paragraphs in unrelated documents that merely mention that identifier.

### 15.2 Full-Text Search

PostgreSQL Full-Text Search is used for lexical retrieval.

Searchable document elements have a precomputed `tsvector` representation and an appropriate GIN index.

The search vector may combine:

- document title;
- section titles;
- element title;
- element text;

with different weights.

Full-text search must use indexes rather than scanning every document element for every request.

### 15.3 Semantic Search

The text query is embedded using the configured embedding provider.

The query vector is compared against stored embeddings using pgvector.

Semantic search is primarily responsible for finding conceptually relevant content even when the query does not use the exact regulatory terminology.

---

## 16. Hybrid Retrieval

For normal natural-language queries, the system should retrieve candidates independently from:

- PostgreSQL FTS;
- pgvector semantic search.

Results are then:

1. merged;
2. deduplicated;
3. ranked;
4. returned as a single result list.

The initial ranking strategy should use Reciprocal Rank Fusion or another simple deterministic fusion technique.

An LLM reranker is explicitly not required for the MVP.

The ranking algorithm must be inspectable and testable.

---

## 17. Search Results

A normal search result represents one logical regulatory element, typically a paragraph or subparagraph.

A result should include enough provenance to identify its exact origin:

- document identifier;
- document title;
- document version;
- document status;
- section path;
- paragraph number;
- source text;
- related assets when applicable;
- source URL when available;
- internal document viewer URL.

The API should support a default result count of 10 and a configurable limit with a reasonable maximum.

---

## 18. Search Debug Mode

The MVP must include a debug representation of search results.

Debug information may include:

- exact lookup match;
- FTS position;
- FTS rank;
- semantic search position;
- vector similarity or distance;
- final fusion score or rank;
- retrieval mechanisms that contributed to the result.

This information is intended for development and evaluation.

It does not need to be prominently exposed in the normal end-user UI.

---

## 19. Search Filters

The search API should support filtering by structured metadata.

Initial filters should include:

- document type;
- document year;
- normalized status;
- document identifier;
- document version where applicable;
- validity at a specified date.

Filtering should happen before or during candidate retrieval when possible rather than only after results have been generated.

---

## 20. Document Viewer

The frontend must include a document viewer inspired by linked-document tools such as Obsidian.

A document page should support:

- document metadata;
- table of contents;
- hierarchical sections;
- paragraphs;
- tables;
- formulas;
- lists;
- notes;
- images;
- deep links to specific elements;
- navigation between resolved references.

Conceptual URLs may look like:

```text
/documents/{document-id}
/documents/{document-id}#5.4.3
```

Following an internal reference should navigate directly to the corresponding target document or element when that reference has been resolved.

---

## 21. Markdown

Markdown is a generated representation, not the canonical source of truth.

The system should support:

```text
structured PostgreSQL representation
    |
    v
Markdown renderer
```

Markdown may be useful for:

- debugging;
- inspection;
- export;
- LLM context in future versions.

The parser must not rely on regenerating structure from Markdown.

---

## 22. Ingestion Pipeline

The ingestion pipeline is staged.

Conceptually:

```text
download
    |
    v
local source snapshot
    |
    v
parse
    |
    v
persist structured representation
    |
    v
resolve references
    |
    +-------------------+
    |                   |
    v                   v
build FTS           build embeddings
                        |
                        v
                     pgvector
```

Embedding generation must not make document ingestion itself fail permanently.

If the embedding provider is temporarily unavailable, parsed and persisted documents remain valid and can be indexed later.

The implementation should make failed stages observable and retryable.

---

## 23. Ingestion State

The exact state model will be defined in the architecture documentation, but the system should distinguish stages such as:

- downloaded;
- parsed;
- persisted;
- indexed;
- failed.

Failures must record the stage and enough error information to diagnose the problem.

---

## 24. CLI

The MVP uses CLI commands rather than an administrative web interface.

Expected capabilities include commands conceptually similar to:

```text
norma download <url>
norma import <path>
norma reparse <document>
norma reindex <document>
norma reindex-embeddings --all
norma resolve-references
norma search "<query>"
```

Exact command names may change during implementation.

Important requirements:

- download and parse are separate operations;
- reparsing must not redownload the document;
- embedding reindexing must not require reparsing;
- source snapshots must remain reusable.

---

## 25. Downloader Behavior

The first downloader supports explicitly provided `sniprf.ru` URLs.

The MVP does not automatically crawl the entire website.

The downloader should:

- avoid duplicate downloads;
- preserve original source content;
- download required images and assets;
- use a descriptive User-Agent;
- avoid aggressive parallel requests;
- respect reasonable rate limits;
- record source metadata;
- calculate content checksums.

If the same unchanged document is requested twice, the system should avoid creating a duplicate snapshot.

If the remote content changed, the new content must not silently overwrite the previous snapshot.

---

## 26. Testing Strategy

Development follows test-driven development where practical.

### 26.1 Unit Tests

Unit tests must:

- run without internet access;
- not access `sniprf.ru`;
- not call Yandex Cloud;
- not call paid external APIs;
- use deterministic fixtures;
- use fake or mocked external adapters.

### 26.2 Integration Tests

Integration tests may use local containerized PostgreSQL with pgvector.

They should verify important interactions such as:

- persistence;
- migrations;
- FTS indexing;
- pgvector retrieval;
- reference resolution;
- ingestion state transitions.

### 26.3 Parser Fixtures

The repository may include small HTML and asset fixtures derived from real-world source structures only when necessary for deterministic tests.

The repository must not contain a downloaded archive of regulatory documents.

### 26.4 Network Tests

Real source and Yandex API checks must be separate from the default unit and integration suites.

They should only run explicitly.

---

## 27. Search Evaluation

Search quality should eventually be measured using a curated dataset.

Each evaluation case should contain at least:

- query;
- expected document;
- expected paragraph or relevant element.

The primary MVP metric is:

```text
Recall@5 >= 0.90
```

on a dataset of at least 50 representative queries across at least 50 ingested documents.

Until the evaluation dataset exists, search behavior may be inspected manually using debug mode.

Search algorithm changes should eventually be evaluated against the same dataset rather than judged only by individual examples.

---

## 28. Development Environment

The local environment should be reproducible.

Docker Compose should provide at least:

- backend;
- frontend;
- PostgreSQL with pgvector.

The project should provide simple top-level development commands such as:

```text
make dev
make check
```

The exact commands will be defined during repository bootstrap.

`make check` should eventually run the canonical validation suite.

---

## 29. API Design

The backend is an independent HTTP API.

The React frontend is a separate client.

FastAPI OpenAPI schemas should be treated as the canonical HTTP contract.

Where practical, frontend TypeScript types should be generated from the OpenAPI schema instead of being maintained manually in parallel.

API handlers must not contain core parsing, search, or domain logic.

---

## 30. Language

Repository content is written in English:

- source code;
- identifiers;
- comments;
- README;
- AGENTS.md;
- architecture documentation;
- API schemas.

The user-facing interface is Russian.

Russian regulatory terminology must be preserved accurately in stored source content.

---

## 31. Repository Data Policy

Real downloaded regulatory documents and source snapshots must not be committed to Git.

The repository should ignore the runtime source-data directory.

Only minimal deterministic fixtures required by automated tests may be committed.

Production and local document storage are operational data, not source code.

---

## 32. Reliability and Provenance

The application is a regulatory search tool.

It must prioritize traceability over generated interpretation.

The system must never fabricate:

- document identifiers;
- paragraph identifiers;
- requirements;
- dates;
- statuses;
- citations;
- source content.

Every search result must be traceable to a stored source snapshot and structured document element.

When a source field cannot be reliably determined, the application should preserve uncertainty rather than inventing a value.

---

## 33. Initial Implementation Order

The project should be developed incrementally.

Recommended sequence:

### Milestone 1 — Repository Bootstrap

- backend skeleton;
- frontend skeleton;
- Docker Compose;
- PostgreSQL + pgvector;
- migrations;
- test infrastructure;
- canonical development commands.

### Milestone 2 — Source Snapshot

- `sniprf.ru` downloader;
- local document directory format;
- manifest format;
- asset downloading;
- duplicate detection;
- offline fixtures.

### Milestone 3 — Structured Parsing

- `SnipRfParser`;
- document metadata extraction;
- hierarchy;
- paragraphs;
- tables;
- formulas;
- notes;
- lists;
- images;
- parser tests.

### Milestone 4 — Persistence and Document Viewer Data

- PostgreSQL document model;
- persistence;
- version/status handling;
- reference extraction;
- reference resolution;
- Markdown generation.

### Milestone 5 — Exact and Full-Text Search

- reference query parser;
- exact document/paragraph lookup;
- PostgreSQL FTS;
- ranking;
- filters;
- CLI search.

### Milestone 6 — Semantic Search

- embedding provider abstraction;
- Yandex provider;
- embedding segments;
- pgvector storage;
- semantic retrieval;
- reindex commands.

### Milestone 7 — Hybrid Search

- FTS and semantic candidate retrieval;
- deduplication;
- rank fusion;
- debug output;
- search API.

### Milestone 8 — Web UI

- search page;
- filters;
- top results;
- debug display for development;
- document viewer;
- internal reference navigation.

### Milestone 9 — Evaluation

- 50+ documents;
- 50+ curated queries;
- Recall@5 measurement;
- retrieval tuning until target quality is reached.

---

## 34. Future Directions

The architecture should leave room for future features without implementing them now.

Possible future capabilities include:

- additional regulatory websites;
- PDF ingestion;
- OCR;
- richer mathematical formula parsing;
- image understanding;
- typo-tolerant search with trigram indexes;
- reranking;
- generated answers based exclusively on retrieved sources;
- project profiles;
- applicability analysis;
- deterministic regulatory rule extraction;
- automated compliance checking;
- historical regulatory state queries;
- scheduled source monitoring;
- user accounts;
- saved projects and searches.

These are future directions and must not inflate the scope of the first retrieval MVP.

---

## 35. Guiding Principle

The first version of `norma-search` should make regulatory information reliably searchable before attempting to make it intelligent.

The priority order is:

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

Search quality, provenance, deterministic processing, and reproducibility are more important than early AI-generated answers.
