# Portable Embedding Database Layer

This is the database/index layer for embedding-backed memory management. It is intentionally separate from D-ACCA admission logic.

```text
canonical records + metadata
  -> materialized fielded embeddings
  -> candidate search / dedupe / clustering / projection suggestions
  -> explicit accepted database changes
  -> D-ACCA may later inspect exact records and governance metadata
```

Embeddings do not replace tags, provenance, authority, staleness, conflicts, or exposure policy. They are rebuildable indexes over those records.

## Record Contract

The source-of-truth row is a portable record:

```text
records
  id TEXT PRIMARY KEY
  text TEXT
  metadata_json TEXT
  source_ref TEXT
  status TEXT
  created_at TEXT
  updated_at TEXT
```

`metadata_json` carries structured fields that must stay explicit:

```json
{
  "project": "alexandria",
  "container_project": "ivy",
  "source_family": "workflow_trace",
  "source_agent": "codex",
  "source_conversation_title": "Alexandria neuron map workbench",
  "tags": ["alexandria", "neuron-map", "ux"],
  "aliases": ["neuron map dissatisfaction", "visual memory map feedback"]
}
```

## Vector Contract

Vectors are fielded and versioned:

```text
vectors
  id TEXT PRIMARY KEY
  owner_type TEXT
  owner_id TEXT
  vector_kind TEXT
  embedding_model TEXT
  embedding_model_version TEXT
  input_template_version TEXT
  input_text TEXT
  input_hash TEXT
  dimensions INTEGER
  vector_json TEXT
  created_at TEXT
```

Important `vector_kind` values:

| Kind | Purpose |
|---|---|
| `content` | What the memory says. Used for semantic lookup, duplicate detection, and split/merge suggestions. |
| `context` | Where and why the memory was created: project, container project, source family, agent, conversation, worktree, source ref. |
| `alias` | How a human may ask for the memory: aliases, guard terms, replay terms, titles. |
| `bundle` | Import/session-level identity for batch management and provenance cleanup. |

Do not collapse these into one generic embedding. The distinction is the point.

## Query Planning

The database layer can combine fielded embeddings with hard metadata filters:

```text
hard filters:
  project = "alexandria"
  status = "active"

weighted vectors:
  content: 0.75
  context: 0.25
```

This returns candidate record IDs and scores. It does not admit evidence into a model prompt.

## Mapping And Graphing

Embedding-derived maps, clusters, and duplicate pairs are stored as projections:

```text
projections
  projection_type
  algorithm
  source_query_json
  artifact_json
  status = proposed | accepted | rejected
```

This keeps graph-like output manipulable without pretending that vector similarity is a real relationship. If a projection becomes product state, accept it explicitly or convert it to a `links` row with evidence.

## Portability

The reference implementation is [portable_embedding_db.py](../ivy_agent_demo/portable_embedding_db.py), but the schema uses only stable text IDs and JSON-compatible fields.

Porting targets:

| Target | Mapping |
|---|---|
| SQLite | Reference adapter; scan cosine is acceptable for small local stores. |
| Postgres/pgvector | `records` and governance fields as relational tables; `vectors.vector_json` becomes `vector(dim)`. |
| DuckDB | Same record/vector tables for local analytics, clustering, and export jobs. |
| Qdrant/Milvus/Weaviate | `vectors` become collections keyed by `owner_id`; `records` stay in SQL/object storage as source of truth. |
| LanceDB/Parquet | Snapshot-oriented local vector analytics; retain the same owner/vector metadata columns. |
| JSONL | `export_snapshot()` is the lossless interchange format. |

## Migration Rules

- Pin `embedding_model`, `embedding_model_version`, `input_template_version`, and `dimensions`.
- Never mix incompatible vector spaces in one query.
- Build shadow indexes for new models or templates.
- Compare old and new top-k results before cutover.
- Keep embeddings disposable; keep records and metadata authoritative.
