# Architecture

## 1. Purpose

This document defines the initial architecture of `norma-search`.

`norma-search` is a retrieval-first system for Russian construction and regulatory documentation. The first milestone is not an AI assistant and not a compliance checker. It is a reliable document ingestion, structuring, browsing, and hybrid search platform with exact source provenance.

This architecture is designed around the following priorities:

1. preserve original source material;
2. parse documents deterministically;
3. keep the structured database as the source of truth;
4. separate source acquisition from parsing;
5. separate lexical, exact, and semantic retrieval;
6. keep search behavior inspectable;
7. make every result traceable to the original source;
8. allow derived data to be rebuilt without redownloading documents;
9. keep external providers replaceable;
10. avoid infrastructure that is not required by the MVP.

---

## 2. System Context

The first supported source is `sniprf.ru`.

The system accepts explicitly provided document URLs through CLI commands.

At a high level:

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

---

## 3. Architectural Style

The backend should follow a modular layered architecture.

The important rule is not the exact folder naming. The important rule is dependency direction.

Recommended dependency direction:

```text
API / CLI
   |
   v
Application Services
   |
   v
Domain Models and Interfaces
   |
   +-----------------------+
   |                       |
   v                       v
Persistence Adapters    External Adapters
```

Infrastructure code may depend on domain/application interfaces.

Domain code must not depend on:

- FastAPI;
- SQLAlchemy;
- PostgreSQL;
- pgvector;
- Yandex SDK or HTTP implementation;
- HTML parser libraries;
- Typer;
- React or frontend concerns.

This keeps source adapters, search backends, and embedding providers replaceable.

---

## 4. Repository Layout

Recommended initial repository structure:

```text
norma-search/
├── AGENTS.md
├── PROJECT.md
├── README.md
├── Makefile
├── docker-compose.yml
├── .env.example
├── .gitignore
│
├── docs/
│   └── architecture.md
│
├── data/
│   └── sources/
│       └── .gitkeep
│
├── backend/
│   ├── AGENTS.md
│   ├── pyproject.toml
│   ├── alembic.ini
│   ├── alembic/
│   │
│   ├── src/
│   │   └── norma_search/
│   │       ├── main.py
│   │       ├── settings.py
│   │       │
│   │       ├── api/
│   │       │   ├── dependencies.py
│   │       │   ├── errors.py
│   │       │   └── routes/
│   │       │       ├── documents.py
│   │       │       └── search.py
│   │       │
│   │       ├── cli/
│   │       │   ├── app.py
│   │       │   └── commands/
│   │       │
│   │       ├── domain/
│   │       │   ├── documents/
│   │       │   ├── ingestion/
│   │       │   ├── references/
│   │       │   └── search/
│   │       │
│   │       ├── application/
│   │       │   ├── documents/
│   │       │   ├── ingestion/
│   │       │   ├── references/
│   │       │   └── search/
│   │       │
│   │       ├── infrastructure/
│   │       │   ├── database/
│   │       │   ├── sources/
│   │       │   │   └── sniprf/
│   │       │   ├── embeddings/
│   │       │   │   └── yandex/
│   │       │   ├── search/
│   │       │   └── storage/
│   │       │
│   │       └── rendering/
│   │           └── markdown/
│   │
│   └── tests/
│       ├── unit/
│       ├── integration/
│       ├── network/
│       └── fixtures/
│           └── sniprf/
│
└── frontend/
    ├── AGENTS.md
    ├── package.json
    ├── vite.config.ts
    └── src/
        ├── app/
        ├── api/
        ├── pages/
        ├── features/
        ├── components/
        └── routes/
```

The exact directory names may evolve, but domain boundaries should remain recognizable.

---

## 5. Runtime Components

The MVP runtime consists of:

```text
frontend
backend
postgres
```

PostgreSQL must have the `vector` extension enabled.

No separate ChromaDB, MongoDB, Neo4j, Redis, or message broker is required for the MVP.

Long-running or retryable ingestion operations may initially be executed synchronously from CLI commands. A job queue can be introduced later if operational needs justify it.

---

## 6. Source Storage

### 6.1 Source Snapshot Directory

Downloaded regulatory source material is operational data and must remain outside Git.

Recommended layout:

```text
data/
  sources/
    sniprf/
      sp-2-13130-2020/
        manifest.json
        source.html
        assets/
          0001.png
          0002.jpg
```

The source directory path should be configurable.

Production storage may later be replaced by S3-compatible object storage behind an abstraction.

### 6.2 Snapshot Immutability

`source.html` is the raw downloaded source.

The downloader must not clean, normalize, rewrite, or reformat it before storage.

Parser code receives a local snapshot and produces structured data independently.

This allows:

- deterministic parser tests;
- reparsing after parser improvements;
- auditing;
- source comparison;
- debugging parser regressions;
- avoiding repeated source requests.

### 6.3 Manifest

A manifest should contain at least:

```json
{
  "schema_version": 1,
  "source_adapter": "sniprf",
  "source_url": "http://sniprf.ru/...",
  "downloaded_at": "2026-08-10T00:00:00Z",
  "content_sha256": "...",
  "document_key": "sp-2-13130-2020",
  "assets": []
}
```

Additional source-specific metadata may be stored under a dedicated object.

Example:

```json
{
  "source_metadata": {
    "detected_title": "...",
    "detected_status": "...",
    "detected_year": 2020
  }
}
```

The manifest is not the canonical parsed document model. It describes the downloaded source snapshot.

---

## 7. Source Adapter Architecture

Each remote source must have explicit source-specific adapters.

Conceptual interfaces:

```python
class SourceDownloader(Protocol):
    async def download(self, request: DownloadRequest) -> SourceSnapshot:
        ...
```

```python
class DocumentParser(Protocol):
    def parse(self, snapshot: SourceSnapshot) -> ParsedDocument:
        ...
```

The first implementations are:

```text
SnipRfDownloader
SnipRfParser
```

A future source may define:

```text
OtherSourceDownloader
OtherSourceParser
```

The parser must never infer which source format it is parsing from arbitrary HTML.

The source identity is explicit in the snapshot manifest and ingestion request.

---

## 8. Downloader Responsibilities

The downloader is responsible for:

- validating supported URLs;
- applying source-specific request behavior;
- using a descriptive User-Agent;
- applying conservative rate limiting;
- downloading raw HTML;
- discovering required image/assets;
- downloading assets;
- calculating checksums;
- writing a manifest;
- preventing accidental duplicate snapshots;
- recording failures clearly.

The downloader is not responsible for:

- document hierarchy detection;
- paragraph extraction;
- table interpretation;
- reference extraction;
- embedding generation;
- database persistence of parsed elements.

---

## 9. Duplicate Download Strategy

Two levels of identity should be considered:

### 9.1 Source URL Identity

If a URL has already been downloaded, the downloader can inspect the existing manifest before creating a new snapshot.

### 9.2 Content Identity

The raw HTML receives a SHA-256 checksum.

If a repeated download produces identical content, the system should not create a duplicate logical snapshot.

If the content changed, the previous source snapshot must not be silently overwritten.

A future implementation may store multiple snapshots of the same source URL.

The MVP may initially keep one current snapshot plus explicit change detection, provided it does not destroy previous information unexpectedly.

---

## 10. Parsed Document Model

Parsing produces a technology-independent `ParsedDocument`.

Conceptually:

```text
ParsedDocument
├── identity
├── metadata
├── source metadata
├── validity metadata
├── elements
├── assets
└── references
```

The parsed representation should be rich enough that the PostgreSQL representation can be built without reading HTML again.

---

## 11. Document Identity

Document identity and version identity must be separate.

Conceptual document identity fields:

```text
document_type
document_number
document_year
normalized_code
title
```

Examples:

```text
СП 2.13130.2020
СНиП 21-01-97
ГОСТ ...
```

`normalized_code` is a canonical machine-comparable representation.

Raw source spelling should also be preserved when useful.

---

## 12. Document Version

A logical document can have one or more versions.

A version may contain:

```text
id
document_id
source_snapshot_id
source_revision_label
effective_from
effective_to
source_status
normalized_status
parser_name
parser_version
created_at
```

Normalized status initially supports:

```text
ACTIVE
EXPIRED
UNKNOWN
```

The source-specific status string must be preserved separately.

The application must not manufacture validity dates when they are not available.

---

## 13. Document Elements

The structured document is an ordered tree.

Initial element types:

```text
HEADING
PARAGRAPH
TABLE
FORMULA
NOTE
LIST
FIGURE
APPENDIX
```

An implementation may use an enum or string discriminator.

Core fields:

```text
id
document_version_id
parent_id
element_type
number
title
text
position
source_locator
metadata
```

### 13.1 `parent_id`

Defines hierarchy.

Example:

```text
HEADING "5"
    HEADING "5.1"
        PARAGRAPH "5.1.1"
        PARAGRAPH "5.1.2"
```

### 13.2 `position`

Defines stable source order within a document version.

The renderer must be able to reproduce the document element sequence using `position`.

### 13.3 `source_locator`

Optional provenance information describing where the element came from in the source HTML.

It may include data such as:

```json
{
  "html_id": "...",
  "dom_path": "...",
  "source_anchor": "..."
}
```

The exact representation should remain flexible and can be stored as JSONB.

---

## 14. Proposed Database Schema

The exact schema will be expressed through SQLAlchemy models and Alembic migrations.

The following tables represent the initial conceptual schema.

---

### 14.1 `documents`

```text
documents
---------
id                  uuid / bigint
document_type       text / enum
document_number     text
document_year       integer nullable
normalized_code     text
title               text
created_at          timestamp
updated_at          timestamp
```

Important indexes:

```text
unique(normalized_code) where appropriate
index(document_type)
index(document_year)
```

If future evidence shows that the same normalized code can represent multiple logical identities, uniqueness rules must be adjusted rather than silently merging data.

---

### 14.2 `source_snapshots`

```text
source_snapshots
----------------
id                  uuid / bigint
source_adapter      text
source_url          text
document_key        text
snapshot_path       text
content_sha256      text
downloaded_at       timestamp
manifest_schema     integer
metadata            jsonb
```

Indexes:

```text
index(source_url)
index(content_sha256)
index(source_adapter)
```

---

### 14.3 `document_versions`

```text
document_versions
-----------------
id                  uuid / bigint
document_id         fk -> documents
source_snapshot_id  fk -> source_snapshots
source_revision     text nullable
effective_from      date nullable
effective_to        date nullable
source_status       text nullable
normalized_status   enum/text
parser_name         text
parser_version      text
created_at          timestamp
```

Indexes:

```text
index(document_id)
index(normalized_status)
index(effective_from)
index(effective_to)
```

---

### 14.4 `document_elements`

```text
document_elements
-----------------
id                  uuid / bigint
document_version_id fk -> document_versions
parent_id           fk -> document_elements nullable
element_type        enum/text
number              text nullable
title               text nullable
text                text nullable
position            integer
source_locator      jsonb
metadata            jsonb
search_vector       tsvector
created_at          timestamp
```

Indexes:

```text
index(document_version_id)
index(parent_id)
index(element_type)
index(number)
unique(document_version_id, position)
GIN(search_vector)
```

The exact uniqueness of `number` must not be assumed because different sections may contain repeated labels or source irregularities.

---

### 14.5 `document_assets`

```text
document_assets
---------------
id                  uuid / bigint
source_snapshot_id  fk -> source_snapshots
document_version_id fk -> document_versions nullable
element_id          fk -> document_elements nullable
asset_type          text
original_url        text nullable
local_path          text
content_sha256      text nullable
mime_type           text nullable
position            integer nullable
metadata            jsonb
```

The asset should preserve its independent source order even when associated with an element.

---

### 14.6 `document_tables`

Tables are first-class elements but require additional structured content.

Recommended model:

```text
document_tables
---------------
element_id           pk/fk -> document_elements
original_html        text nullable
structured_data      jsonb
caption              text nullable
```

`structured_data` should represent rows/cells without requiring Markdown parsing.

Example:

```json
{
  "rows": [
    {
      "cells": [
        {"text": "Толщина", "rowspan": 1, "colspan": 1},
        {"text": "Требование", "rowspan": 1, "colspan": 1}
      ]
    }
  ]
}
```

The exact structure should support merged cells.

---

### 14.7 `document_references`

```text
document_references
-------------------
id                      uuid / bigint
source_element_id       fk -> document_elements
reference_type          text
raw_text                text

target_document_code    text nullable
target_document_id      fk -> documents nullable
target_element_number   text nullable
target_element_id       fk -> document_elements nullable

resolution_status       text
metadata                jsonb
```

Example statuses:

```text
RESOLVED
UNRESOLVED
AMBIGUOUS
```

Indexes:

```text
index(source_element_id)
index(target_document_id)
index(target_element_id)
index(target_document_code)
index(resolution_status)
```

---

### 14.8 `embedding_segments`

Semantic indexing must not force artificial chunks into the canonical document model.

Use separate internal embedding segments:

```text
embedding_segments
------------------
id                  uuid / bigint
element_id          fk -> document_elements
segment_index       integer
embedding_text      text
embedding_model     text
embedding_dimension integer
embedding           vector(...)
created_at          timestamp
```

Indexes:

```text
index(element_id)
unique(element_id, segment_index, embedding_model)
vector index depending on selected pgvector strategy
```

A logical paragraph can have:

```text
paragraph 5.4.3
    |
    +-- segment 0
    +-- segment 1
    +-- segment 2
```

Search output deduplicates all segments back to `paragraph 5.4.3`.

---

### 14.9 `ingestion_runs`

Operational visibility should be persisted.

```text
ingestion_runs
--------------
id                  uuid / bigint
source_snapshot_id  fk nullable
document_version_id fk nullable
operation           text
status              text
started_at          timestamp
finished_at         timestamp nullable
error_stage         text nullable
error_message       text nullable
metadata            jsonb
```

This table should not become a complex workflow engine. Its purpose is observability and retry diagnostics.

---

## 15. FTS Representation

`tsvector` is not an embedding.

It is PostgreSQL's lexical full-text representation.

The FTS representation should be generated from selected element fields.

Conceptually:

```text
weight A:
- element title
- direct section/subsection titles

weight B:
- document title
- paragraph text

weight C:
- additional parent context
```

Exact weighting must be tuned with search evaluation rather than treated as permanent architecture.

Example conceptual expression:

```text
setweight(title_vector, 'A')
||
setweight(section_vector, 'A')
||
setweight(document_title_vector, 'B')
||
setweight(text_vector, 'B')
```

A GIN index must be created on the resulting `tsvector`.

---

## 16. Embedding Representation

Semantic embeddings are separate from FTS.

### 16.1 Embedding Provider Interface

Conceptual interface:

```python
class EmbeddingProvider(Protocol):
    async def embed_documents(self, texts: list[str]) -> list[Embedding]:
        ...

    async def embed_query(self, text: str) -> Embedding:
        ...
```

Initial implementation:

```text
YandexEmbeddingProvider
```

Tests use:

```text
FakeEmbeddingProvider
```

Normal unit/integration tests must not call Yandex.

### 16.2 Semantic Search Interface

Conceptual interface:

```python
class SemanticSearchIndex(Protocol):
    async def upsert(self, segments: list[EmbeddingSegment]) -> None:
        ...

    async def delete_for_elements(self, element_ids: list[ElementId]) -> None:
        ...

    async def search(
        self,
        query_embedding: Embedding,
        filters: SearchFilters,
        limit: int,
    ) -> list[SemanticCandidate]:
        ...
```

Initial implementation:

```text
PgVectorSemanticSearchIndex
```

Application services must depend on the interface rather than pgvector directly.

---

## 17. Embedding Text Construction

The embedding text for a paragraph should include semantic context without changing displayed source text.

Recommended conceptual form:

```text
Document: СП 2.13130.2020
Title: ...
Section: ...
Subsection: ...
Paragraph: 5.4.3

<original paragraph text>
```

The builder should be a deterministic component:

```text
EmbeddingTextBuilder
```

This allows retrieval experiments without changing parser data.

Embedding text is derived data and can be regenerated.

---

## 18. Large Element Segmentation

A logical element remains one canonical element even if it requires several embedding segments.

Segmenting rules should be deterministic.

The segmentation algorithm should:

- preserve order;
- avoid crossing logical element boundaries;
- prefer sentence or block boundaries;
- include sufficient parent context in each segment;
- retain the source element identifier.

Segmentation exists only for semantic indexing.

It must not affect:

- document navigation;
- source citations;
- exact paragraph lookup;
- FTS element identity.

---

## 19. Table Search Architecture

Tables require two separate concerns:

```text
table rendering
table retrieval
```

### 19.1 Rendering

Rendering uses:

- original HTML where safe/appropriate;
- structured rows/cells;
- document context.

### 19.2 Retrieval

Initial semantic representation may include:

```text
document title
section path
table caption
column headers
row text
```

Large tables may generate multiple embedding segments.

A semantic match to a table may be surfaced through the surrounding logical paragraph when appropriate.

The architecture must not assume that the entire table will always be shown as one search result.

Future row-level extraction should be possible from `structured_data`.

---

## 20. Images

Images are not embedded semantically in the MVP.

The system does not infer what an image means.

Image association rules may use source proximity:

```text
nearest preceding/following logical element
```

but the original position remains authoritative.

The viewer should display associated or nearby images when showing the relevant source context.

No computer vision or OCR pipeline is part of the MVP.

---

## 21. Formula Handling

Formulas are preserved in their original available representation.

Possible source forms:

```text
text
HTML
MathML
LaTeX-like text
image
```

The parser should preserve source content rather than normalize aggressively.

If a formula is available only as an image:

- preserve the asset;
- associate it with the formula element;
- render it;
- do not attempt OCR.

---

## 22. Reference Extraction

Reference extraction should be deterministic where possible.

It should recognize patterns such as:

```text
СП 2.13130.2020
СНиП 21-01-97
ГОСТ ...
пункт 5.4.3
п. 5.4.3
таблица 6.2
приложение А
```

The implementation should normalize recognized targets but preserve `raw_text`.

Reference extraction is independent from reference resolution.

Pipeline:

```text
raw element text
    |
    v
ReferenceExtractor
    |
    v
Unresolved/Partially Resolved Reference
    |
    v
ReferenceResolver
    |
    v
Resolved relation
```

---

## 23. Reference Resolution

Resolution may run:

- immediately after import;
- after another document is added;
- manually via CLI.

The resolver should support:

```text
document -> document
element -> document
element -> element within same document
element -> element in another document
```

A reference must not be falsely marked resolved if multiple targets are plausible.

Ambiguity must be represented explicitly.

---

## 24. Document Graph

The reference network forms a graph conceptually.

The MVP stores graph edges in `document_references`.

Typical queries are expected to be simple:

```text
what does this paragraph reference?
what references this document?
which unresolved links target this code?
```

PostgreSQL is sufficient.

Recursive SQL can be used later for limited multi-hop traversal.

No dedicated graph database should be introduced until there is a demonstrated product requirement.

---

## 25. Ingestion Pipeline

Ingestion is a staged process.

```text
URL
 |
 v
[1] Download
 |
 v
Source Snapshot
 |
 v
[2] Parse
 |
 v
ParsedDocument
 |
 v
[3] Persist
 |
 v
PostgreSQL Canonical Model
 |
 +---------------------+
 |                     |
 v                     v
[4] Resolve refs     [5] Build FTS
 |
 v
[6] Build embedding texts
 |
 v
[7] Generate embeddings
 |
 v
[8] Store pgvector index
```

Stages should be callable independently where practical.

---

## 26. Ingestion Failure Semantics

A failure in a later derived stage must not invalidate successful earlier stages.

Examples:

### Yandex unavailable

```text
download        success
parse           success
persist         success
FTS             success
embeddings      failed
```

The document remains available for:

- browsing;
- exact lookup;
- FTS search.

The semantic index can be rebuilt later.

### Parser failure

```text
download        success
parse           failed
```

The snapshot remains available for debugging and reparsing.

---

## 27. Reparse Workflow

A reparse operation should:

1. load the existing local snapshot;
2. run the currently selected parser;
3. validate the parsed representation;
4. replace the derived document-version element tree transactionally where possible;
5. rebuild references;
6. rebuild FTS;
7. mark embeddings stale;
8. regenerate embeddings separately.

The source snapshot is not downloaded again.

Reparse must not silently delete unrelated versions of the same document.

---

## 28. Reindex Workflow

Derived search indexes must be independently rebuildable.

Examples:

```text
reindex FTS
reindex semantic embeddings
resolve references again
```

Changing the embedding model must not require:

- redownloading;
- reparsing;
- rewriting canonical element content.

---

## 29. Search Architecture

Search begins with query interpretation.

```text
User Query
    |
    v
Query Normalizer
    |
    v
Reference Query Parser
    |
    +-----------------------------+
    |                             |
reference-like                natural language
    |                             |
    v                             v
Exact Lookup             +-------+-------+
                         |               |
                         v               v
                    PostgreSQL FTS    Semantic
                                         |
                                      pgvector
                         |               |
                         +-------+-------+
                                 |
                                 v
                              Fusion
                                 |
                                 v
                           Deduplication
                                 |
                                 v
                              Top N
```

---

## 30. Query Normalization

Normalization may perform:

- whitespace cleanup;
- Unicode normalization;
- consistent document prefix formatting;
- punctuation normalization;
- common abbreviation handling.

Normalization must not erase information needed for exact references.

Raw query should be retained for debug output.

---

## 31. Reference Query Parser

The parser identifies structured search intents without LLM use.

Examples:

```text
СП 2.13130.2020
пункт 5.4.3 СП 2.13130.2020
таблица 6.2 СП ...
```

Result conceptually:

```json
{
  "kind": "element_reference",
  "document_code": "СП 2.13130.2020",
  "element_type": "paragraph",
  "element_number": "5.4.3"
}
```

Exact structured results should outrank incidental textual mentions.

---

## 32. Lexical Search

Lexical retrieval uses PostgreSQL FTS.

Interface concept:

```python
class LexicalSearchIndex(Protocol):
    async def search(
        self,
        query: str,
        filters: SearchFilters,
        limit: int,
    ) -> list[LexicalCandidate]:
        ...
```

Initial implementation:

```text
PostgresFullTextSearchIndex
```

This keeps FTS ranking logic out of the general SearchService.

---

## 33. Semantic Search

The query is embedded using `EmbeddingProvider`.

The resulting vector is passed to `SemanticSearchIndex`.

The semantic layer returns segment-level candidates.

These are mapped back to logical elements before final result construction.

The semantic search implementation should expose enough debug information to understand:

- vector distance/similarity;
- segment identifier;
- semantic rank.

---

## 34. Search Filters

Initial filters:

```text
document_type
document_year
status
document_id
document_version_id
valid_at
```

Filters should be pushed into retrieval queries where possible.

For `valid_at`, version applicability conceptually means:

```text
effective_from is null or effective_from <= valid_at

and

effective_to is null or effective_to >= valid_at
```

Source semantics may require refinement later.

---

## 35. Hybrid Fusion

The initial hybrid ranking algorithm should be deterministic and simple.

Recommended first implementation:

```text
Reciprocal Rank Fusion
```

Conceptual formula:

```text
score(d) =
    1 / (k + lexical_rank(d))
  + 1 / (k + semantic_rank(d))
```

Exact lookup results are handled separately and may receive explicit priority.

The fusion layer must not assume FTS score and vector distance are directly comparable.

---

## 36. Deduplication

Semantic search operates on embedding segments.

FTS operates on logical elements.

Final results operate on logical elements.

Therefore deduplication is required.

Example:

```text
semantic:
paragraph 5.4.3 segment 0
paragraph 5.4.3 segment 1

FTS:
paragraph 5.4.3

final:
paragraph 5.4.3
```

Debug information may retain all contributing candidates.

---

## 37. Search Result Model

Conceptual API result:

```json
{
  "element_id": "...",
  "document": {
    "id": "...",
    "code": "СП 2.13130.2020",
    "title": "...",
    "status": "ACTIVE"
  },
  "version": {
    "id": "...",
    "effective_from": null,
    "effective_to": null
  },
  "element": {
    "type": "PARAGRAPH",
    "number": "5.4.3",
    "title": null,
    "text": "..."
  },
  "section_path": [
    {"number": "5", "title": "..."},
    {"number": "5.4", "title": "..."}
  ],
  "assets": [],
  "references": [],
  "match": {
    "matched_by": ["full_text", "semantic"]
  }
}
```

Debug fields should be included only when requested.

---

## 38. Search Debug Model

Possible debug information:

```json
{
  "query": {
    "raw": "...",
    "normalized": "...",
    "parsed_reference": null
  },
  "full_text": {
    "rank": 2,
    "score": 0.31
  },
  "semantic": {
    "rank": 1,
    "distance": 0.14,
    "segment_id": "..."
  },
  "fusion": {
    "rank": 1,
    "score": 0.0325
  }
}
```

Exact numeric representations may change.

The debug API is intended for development and evaluation, not as a stable end-user contract.

---

## 39. Search Evaluation Boundary

Retrieval quality must be measurable without frontend involvement.

Evaluation should call the application-level search service or HTTP API and compare logical result IDs.

The future evaluation dataset should include:

```text
query
expected_document
expected_element
optional filters
```

Primary target:

```text
Recall@5 >= 0.90
```

on at least 50 curated queries across at least 50 ingested documents.

---

## 40. Markdown Rendering

Markdown is derived from the structured database.

Flow:

```text
PostgreSQL
    |
    v
DocumentRepository
    |
    v
MarkdownRenderer
    |
    v
Markdown
```

Markdown must not become an intermediate canonical parsing format.

Potential uses:

- debugging;
- export;
- future LLM context;
- manual inspection.

---

## 41. REST API Boundaries

Initial API areas:

```text
/documents
/search
```

Possible endpoints:

```text
GET /api/documents/{id}
GET /api/documents/{id}/elements/{element_id}
GET /api/documents/{id}/markdown

GET /api/search
```

Exact paths should be refined during API implementation.

The API should not expose internal SQLAlchemy models directly.

Use explicit Pydantic request/response schemas.

---

## 42. Search API

Conceptual request:

```http
GET /api/search?q=огнестойкость&limit=10&debug=true
```

Possible filters:

```text
document_type
year
status
document_id
valid_at
```

The search endpoint calls one application service.

FastAPI route handlers should not:

- construct FTS queries;
- call pgvector directly;
- call Yandex directly;
- parse document references directly.

---

## 43. Document API

The document viewer requires structured document data.

The API should support:

- document metadata;
- ordered element tree;
- assets;
- resolved references;
- unresolved references where useful;
- target anchors.

The frontend should not reconstruct hierarchy from arbitrary paragraph strings.

---

## 44. Frontend Architecture

The frontend remains a conventional React SPA.

Recommended responsibilities:

```text
pages
- SearchPage
- DocumentPage

features
- search
- document-viewer

api
- generated/openapi types
- HTTP client

components
- shared visual primitives
```

Ant Design is the component library.

React Router DOM handles navigation.

No Redux is required initially.

Local component state, URL state, and lightweight hooks should be sufficient for the MVP.

---

## 45. Search UI

Initial search UI should support:

- query input;
- filters;
- top results;
- document code;
- paragraph number;
- result excerpt;
- match source indicator;
- link to document location.

Development/debug mode may additionally show:

```text
FTS rank
semantic rank
vector distance
fusion rank
```

---

## 46. Document Viewer UX

The viewer is inspired by linked-document tools.

Required capabilities:

- table of contents;
- stable anchors;
- section hierarchy;
- paragraph numbering;
- tables;
- formulas;
- notes;
- lists;
- images;
- resolved clickable references;
- deep linking.

Conceptual routes:

```text
/documents/{documentId}
/documents/{documentId}#5.4.3
```

The exact anchor encoding may use stable internal IDs if raw paragraph numbers are ambiguous.

Human-readable anchors should be preserved when safe.

---

## 47. Internal Link Resolution in UI

A resolved reference may map to:

```text
document only
document + element
same-document element
```

The API should provide target identifiers rather than forcing the frontend to parse raw citation text.

Example:

```json
{
  "raw_text": "пункт 5.4.3",
  "status": "RESOLVED",
  "target": {
    "document_id": "...",
    "element_id": "..."
  }
}
```

---

## 48. CLI Architecture

Typer is used for CLI.

The CLI calls application services just like HTTP routes.

It must not duplicate core business logic.

Initial conceptual commands:

```text
norma download <url>
norma import <snapshot-path>
norma reparse <document>
norma reindex <document>
norma reindex-embeddings --all
norma resolve-references
norma search "<query>"
```

Potential helper commands:

```text
norma inspect <document>
norma list-snapshots
norma list-unresolved-references
```

Exact names may change.

---

## 49. Application Services

Expected application-level services include:

```text
DownloadSourceService
ImportDocumentService
ReparseDocumentService
ResolveReferencesService
BuildFullTextIndexService
BuildEmbeddingsService
SearchService
GetDocumentService
RenderMarkdownService
```

Services orchestrate domain interfaces and repositories.

They should remain small enough to test independently.

---

## 50. Repository Interfaces

Conceptual repository boundaries:

```python
class DocumentRepository(Protocol):
    ...
```

```python
class SourceSnapshotRepository(Protocol):
    ...
```

```python
class ReferenceRepository(Protocol):
    ...
```

Infrastructure implementations use SQLAlchemy/PostgreSQL.

Application/domain tests may use in-memory fakes where useful.

Avoid creating a generic repository abstraction that hides all useful database behavior.

Repositories should exist around meaningful aggregates or workflows.

---

## 51. Transaction Boundaries

Database writes that create or replace a parsed document representation should be transactional.

Examples:

```text
create document/version/elements
replace parsed element tree during reparse
resolve a set of references
```

External API calls must not be kept inside long database transactions.

For example:

```text
bad:
open transaction
call Yandex
wait
write embedding
commit

better:
read pending segments
call Yandex
open short transaction
persist embeddings
commit
```

---

## 52. Configuration

Configuration must be provided through environment variables and typed settings.

Potential variables:

```text
DATABASE_URL
SOURCE_DATA_DIR

YANDEX_API_KEY / authentication-specific settings
YANDEX_EMBEDDING_MODEL

SEARCH_DEFAULT_LIMIT
SEARCH_MAX_LIMIT
SEARCH_RRF_K
```

Secrets must never be committed.

`.env.example` contains names and safe examples only.

---

## 53. Logging

Structured logging should record meaningful pipeline context.

Useful fields:

```text
operation
document_id
document_version_id
source_snapshot_id
source_url
parser_name
parser_version
stage
```

Do not log:

- API secrets;
- authentication tokens;
- full sensitive request headers.

Search debug details belong in explicit debug structures rather than uncontrolled logs.

---

## 54. Error Model

Errors should be categorized.

Examples:

```text
SourceDownloadError
UnsupportedSourceError
SnapshotValidationError
DocumentParseError
PersistenceError
ReferenceResolutionError
EmbeddingProviderError
SearchError
```

Infrastructure exceptions should be translated into meaningful application-level errors before reaching API/CLI presentation.

---

## 55. Idempotency

Important operations should be safe to retry.

Examples:

```text
download same unchanged URL
resolve references
build FTS
build embeddings for same model
```

Repeated indexing must not create duplicate semantic segments.

A combination such as:

```text
element_id
segment_index
embedding_model
```

should identify semantic records reliably.

---

## 56. Parser Determinism

Given the same:

```text
source snapshot
parser version
```

the parser should produce the same structured output.

No network access.

No current-date-dependent behavior unless the date is passed explicitly.

No LLM calls.

This property is critical for regression testing.

---

## 57. Parser Validation

Before persistence, parsed output should pass structural validation.

Examples:

- document identity exists;
- positions are unique and ordered;
- parent references point to existing parsed elements;
- assets reference valid local files;
- element types are recognized;
- table structured data matches basic schema;
- source paths do not escape the snapshot directory.

Validation errors should fail parsing before partial canonical persistence.

---

## 58. Security Considerations

Downloaded HTML is untrusted external content.

The system must not:

- execute scripts from downloaded pages;
- serve arbitrary raw HTML without sanitization;
- trust remote filenames;
- allow asset paths to escape controlled storage;
- execute content embedded in documents.

The frontend document viewer should render structured content rather than blindly injecting raw `source.html`.

If original table HTML is rendered, it must be sanitized or converted through structured data.

---

## 59. Asset Security

Asset downloader must:

- normalize filenames;
- reject unsafe paths;
- enforce reasonable size limits;
- record content type;
- avoid executing downloaded content.

Future production deployments should consider object storage and isolated static serving.

---

## 60. Testing Architecture

Testing is divided into three categories.

### 60.1 Unit

No network.

Examples:

- reference parser;
- query parser;
- source URL validation;
- HTML structural extraction;
- embedding text builder;
- RRF;
- result deduplication;
- status normalization.

### 60.2 Integration

Uses local PostgreSQL with pgvector.

Examples:

- SQLAlchemy repositories;
- migrations;
- FTS;
- vector search;
- filters;
- persistence;
- reference resolution;
- transactional reparse.

### 60.3 Network

Explicitly invoked.

Examples:

- real SnipRF download;
- real Yandex embedding request.

Network tests must not run as part of the default validation suite.

---

## 61. Parser Fixtures

Small source fixtures are committed under:

```text
backend/tests/fixtures/sniprf/
```

Fixtures should cover representative cases:

```text
basic document
nested headings
table
image
formula
note/list
internal reference
external reference
expired status
```

Fixtures should remain minimal.

Do not commit a full normative corpus.

---

## 62. Tooling

Recommended backend tooling:

```text
uv
pytest
pytest-asyncio
Ruff
Pyright
Alembic
```

The project should use a single canonical validation command.

Example:

```text
make check
```

Potential contents:

```text
ruff format --check
ruff check
pyright
pytest
```

Integration tests may require Docker/PostgreSQL.

Network tests must remain separate.

---

## 63. Docker Compose

Initial Compose services:

```text
postgres
backend
frontend
```

PostgreSQL image must provide pgvector.

Persistent database volume and source data directory should remain outside container ephemeral layers.

Example conceptual mounts:

```text
./data:/app/data
postgres_data:/var/lib/postgresql/data
```

Exact paths will be defined during implementation.

---

## 64. OpenAPI Contract

FastAPI OpenAPI is the canonical backend/frontend HTTP contract.

The frontend should generate TypeScript types from OpenAPI where practical.

This reduces duplicated API schema definitions.

Generation may be part of:

```text
make generate-api
```

The generated client should not dictate backend domain structure.

---

## 65. Performance Expectations

The MVP dataset is small enough that architecture should prioritize correctness over premature optimization.

Expected scale:

```text
dozens to hundreds of documents initially
thousands to tens of thousands of logical elements
multiple embedding segments per large element
```

PostgreSQL FTS must use GIN indexing.

pgvector should initially use a supported vector index strategy only when measurements justify it.

Exact index selection and tuning should be benchmark-driven.

---

## 66. pgvector Index Strategy

Do not hard-code advanced vector tuning prematurely.

Initial development may use exact vector search on small datasets.

When corpus size grows, introduce a pgvector approximate index such as HNSW if measured latency requires it.

Search quality evaluation must be rerun after index/tuning changes.

The abstraction boundary around `SemanticSearchIndex` prevents application code from depending on a particular index type.

---

## 67. Data Rebuildability

The system should distinguish data by rebuild cost.

### Irreplaceable / preserved

```text
source.html
downloaded assets
manifest
source metadata
```

### Canonical structured data

```text
documents
document versions
document elements
tables
references
```

This can be reconstructed from snapshots, but PostgreSQL remains the runtime source of truth.

### Fully derived

```text
Markdown
FTS vectors
embedding text
embeddings
search debug metrics
```

Derived data must have explicit rebuild paths.

---

## 68. No LLM in the MVP Retrieval Path

The first search architecture contains no generative LLM.

Allowed AI-related component:

```text
embedding model
```

Flow:

```text
query
    |
    v
query embedding
    |
    v
vector similarity
```

There is no:

```text
retrieved text -> LLM -> generated regulatory answer
```

in the initial MVP.

This boundary allows retrieval quality to be measured independently.

---

## 69. Future LLM Integration Boundary

If generated answers are added later, they should consume `SearchResult` objects from the existing search service.

Conceptually:

```text
SearchService
    |
    v
top source results
    |
    v
AnswerGenerator
```

The LLM must not bypass the retrieval system and answer regulatory questions from model memory.

This future component is outside the MVP.

---

## 70. Future Source Expansion

Adding another source should require new source-specific infrastructure:

```text
SourceDownloader
DocumentParser
```

but should reuse:

```text
ParsedDocument
persistence
reference extraction/resolution
FTS
embeddings
search
viewer
```

This is why source parsing cannot leak into the canonical database model.

---

## 71. Architectural Decisions Summary

### ADR-like Decision 1

**Use PostgreSQL as the primary database.**

Reason:

- relational document/version/reference model;
- FTS support;
- JSONB for irregular metadata;
- pgvector support;
- reduces infrastructure count.

### ADR-like Decision 2

**Use pgvector instead of ChromaDB for the MVP.**

Reason:

- semantic records naturally reference PostgreSQL document elements;
- simpler consistency;
- one operational database;
- still hidden behind `SemanticSearchIndex`.

### ADR-like Decision 3

**Use source-specific parsers.**

Reason:

- deterministic behavior;
- HTML structures differ by source;
- easier regression testing;
- avoids fragile universal heuristics.

### ADR-like Decision 4

**Preserve raw source snapshots locally.**

Reason:

- reparsing;
- debugging;
- auditability;
- reduced source traffic.

### ADR-like Decision 5

**Canonical document structure is not Markdown.**

Reason:

- structured links;
- tables;
- assets;
- versions;
- search metadata;
- reliable navigation.

Markdown remains derived.

### ADR-like Decision 6

**Use logical regulatory elements rather than arbitrary chunks as canonical searchable entities.**

Embedding segments may be introduced internally when model limits require them.

### ADR-like Decision 7

**Use hybrid retrieval.**

Mechanisms:

- exact reference lookup;
- PostgreSQL FTS;
- semantic pgvector search;
- deterministic rank fusion.

### ADR-like Decision 8

**No dedicated graph database.**

References are relational edges in PostgreSQL.

### ADR-like Decision 9

**No LLM-generated answers in the initial MVP.**

Embedding generation is allowed; answer generation is deferred.

---

## 72. Initial Milestone Boundaries

### Milestone 1: Repository and Infrastructure

Deliver:

- repository layout;
- FastAPI skeleton;
- React/Vite skeleton;
- Docker Compose;
- PostgreSQL with pgvector;
- SQLAlchemy/Alembic;
- Ruff/Pyright/pytest;
- `make dev`;
- `make check`.

Do not implement document parsing yet.

### Milestone 2: Source Snapshot Layer

Deliver:

- `SnipRfDownloader`;
- manifest;
- asset storage;
- checksum;
- duplicate handling;
- offline tests.

### Milestone 3: Parser

Deliver:

- `SnipRfParser`;
- parsed document domain types;
- headings;
- paragraphs;
- tables;
- images;
- formulas;
- notes;
- lists;
- source references;
- parser fixtures.

### Milestone 4: Canonical Persistence

Deliver:

- document schema;
- versions/status;
- elements;
- tables/assets;
- persistence;
- parser version tracking;
- reparse command.

### Milestone 5: References and Exact Lookup

Deliver:

- reference extractor;
- resolver;
- unresolved references;
- exact document lookup;
- exact paragraph/table lookup.

### Milestone 6: FTS

Deliver:

- `tsvector`;
- GIN index;
- lexical search interface;
- filters;
- debug rank.

### Milestone 7: Embeddings and pgvector

Deliver:

- `EmbeddingProvider`;
- Yandex implementation;
- fake provider;
- embedding text builder;
- segments;
- `SemanticSearchIndex`;
- pgvector implementation;
- reindex command.

### Milestone 8: Hybrid Search API

Deliver:

- SearchService;
- exact routing;
- FTS candidates;
- semantic candidates;
- RRF;
- deduplication;
- debug mode;
- REST search endpoint.

### Milestone 9: Frontend

Deliver:

- search page;
- filters;
- results;
- debug display;
- document viewer;
- anchors;
- reference navigation.

### Milestone 10: Evaluation

Deliver:

- evaluation dataset format;
- Recall@5 runner;
- 50 documents;
- 50 queries;
- >= 90% top-5 target.

---

## 73. Definition of Architectural Success

The architecture is working as intended when:

- a downloaded document can be reparsed without internet access;
- changing parser code does not require redownloading source data;
- changing embedding model does not require reparsing documents;
- search can operate without semantic embeddings if the provider is unavailable;
- every displayed search result maps to a canonical document element;
- exact document references outrank incidental mentions;
- FTS and semantic retrieval can be debugged independently;
- search index implementations can be replaced behind interfaces;
- the viewer does not depend on raw source HTML execution;
- no real normative corpus needs to be committed to Git;
- the system can reach the search-quality target without introducing an LLM answer generator.

---

## 74. Guiding Constraint

When choosing between a clever implementation and an inspectable implementation, prefer the inspectable implementation.

`norma-search` is handling normative source material. Search quality must be explainable, source-preserving, testable, and reproducible before the system becomes more autonomous.
