from __future__ import annotations

import hashlib
import json
import math
import re
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol


SCHEMA_VERSION = "portable_embedding_db.v0.1"


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def canonical_json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def stable_id(prefix: str, *parts: str, length: int = 16) -> str:
    digest = sha256_text("\x1f".join(parts))[:length]
    return f"{prefix}_{digest}"


def tokenize(value: str) -> list[str]:
    return re.findall(r"[a-z0-9_]+", value.lower())


def normalize_vector(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in vector))
    if not norm:
        return [0.0 for _ in vector]
    return [float(v) / norm for v in vector]


def cosine(a: list[float], b: list[float]) -> float:
    if len(a) != len(b):
        raise ValueError(f"vector dimension mismatch: {len(a)} != {len(b)}")
    return sum(x * y for x, y in zip(a, b))


class EmbeddingBackend(Protocol):
    model: str
    model_version: str
    dimensions: int

    def embed(self, text: str) -> list[float]:
        ...


@dataclass(frozen=True)
class HashEmbeddingBackend:
    """Deterministic local fallback for tests and offline database plumbing."""

    dimensions: int = 256
    model: str = "stdlib-hash-bow"
    model_version: str = "v1"

    def embed(self, text: str) -> list[float]:
        vec = [0.0] * self.dimensions
        for token in tokenize(text):
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            idx = int.from_bytes(digest[:4], "big") % self.dimensions
            vec[idx] += 1.0
        return normalize_vector(vec)


@dataclass(frozen=True)
class StoredRecord:
    id: str
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)
    source_ref: str | None = None
    status: str = "active"
    created_at: str = field(default_factory=utc_now)
    updated_at: str = field(default_factory=utc_now)


@dataclass(frozen=True)
class StoredVector:
    id: str
    owner_type: str
    owner_id: str
    vector_kind: str
    embedding_model: str
    embedding_model_version: str
    input_template_version: str
    input_text: str
    input_hash: str
    dimensions: int
    vector: list[float]
    created_at: str


@dataclass(frozen=True)
class SearchHit:
    owner_type: str
    owner_id: str
    score: float
    scores_by_kind: dict[str, float]
    record: StoredRecord | None = None


class SQLitePortableEmbeddingStore:
    """Portable embedding index with SQLite as the reference adapter.

    The table shapes intentionally use stable text IDs, JSON columns, and
    owner_type/owner_id pairs so the same logical data can be moved to
    Postgres, DuckDB, Qdrant, Milvus, LanceDB, or JSONL snapshots.
    """

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def init_schema(self) -> None:
        conn = self.connect()
        try:
            with conn:
                conn.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS records (
                        id TEXT PRIMARY KEY,
                        text TEXT NOT NULL,
                        metadata_json TEXT NOT NULL,
                        source_ref TEXT,
                        status TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS vectors (
                        id TEXT PRIMARY KEY,
                        owner_type TEXT NOT NULL,
                        owner_id TEXT NOT NULL,
                        vector_kind TEXT NOT NULL,
                        embedding_model TEXT NOT NULL,
                        embedding_model_version TEXT NOT NULL,
                        input_template_version TEXT NOT NULL,
                        input_text TEXT NOT NULL,
                        input_hash TEXT NOT NULL,
                        dimensions INTEGER NOT NULL,
                        vector_json TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        UNIQUE (
                            owner_type,
                            owner_id,
                            vector_kind,
                            embedding_model,
                            embedding_model_version,
                            input_template_version,
                            input_hash
                        )
                    );

                    CREATE TABLE IF NOT EXISTS links (
                        id TEXT PRIMARY KEY,
                        from_owner_type TEXT NOT NULL,
                        from_owner_id TEXT NOT NULL,
                        relation TEXT NOT NULL,
                        to_owner_type TEXT NOT NULL,
                        to_owner_id TEXT NOT NULL,
                        status TEXT NOT NULL,
                        source TEXT NOT NULL,
                        evidence_json TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS projections (
                        id TEXT PRIMARY KEY,
                        projection_type TEXT NOT NULL,
                        algorithm TEXT NOT NULL,
                        source_query_json TEXT NOT NULL,
                        artifact_json TEXT NOT NULL,
                        status TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS query_logs (
                        id TEXT PRIMARY KEY,
                        query_text TEXT,
                        query_plan_json TEXT NOT NULL,
                        result_ids_json TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    );

                    CREATE INDEX IF NOT EXISTS idx_records_status ON records(status);
                    CREATE INDEX IF NOT EXISTS idx_vectors_owner ON vectors(owner_type, owner_id);
                    CREATE INDEX IF NOT EXISTS idx_vectors_lookup
                        ON vectors(vector_kind, embedding_model, embedding_model_version, dimensions);
                    CREATE INDEX IF NOT EXISTS idx_links_from ON links(from_owner_type, from_owner_id);
                    CREATE INDEX IF NOT EXISTS idx_links_to ON links(to_owner_type, to_owner_id);
                    CREATE INDEX IF NOT EXISTS idx_projections_status ON projections(status);
                    """
                )
        finally:
            conn.close()

    def upsert_record(
        self,
        record_id: str,
        text: str,
        *,
        metadata: dict[str, Any] | None = None,
        source_ref: str | None = None,
        status: str = "active",
        created_at: str | None = None,
    ) -> StoredRecord:
        now = utc_now()
        record = StoredRecord(
            id=record_id,
            text=text,
            metadata=metadata or {},
            source_ref=source_ref,
            status=status,
            created_at=created_at or now,
            updated_at=now,
        )
        conn = self.connect()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO records
                    (id, text, metadata_json, source_ref, status, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        text = excluded.text,
                        metadata_json = excluded.metadata_json,
                        source_ref = excluded.source_ref,
                        status = excluded.status,
                        updated_at = excluded.updated_at
                    """,
                    (
                        record.id,
                        record.text,
                        canonical_json(record.metadata),
                        record.source_ref,
                        record.status,
                        record.created_at,
                        record.updated_at,
                    ),
                )
            return record
        finally:
            conn.close()

    def get_record(self, record_id: str) -> StoredRecord | None:
        conn = self.connect()
        try:
            row = conn.execute("SELECT * FROM records WHERE id = ?", (record_id,)).fetchone()
            return self._record_from_row(row) if row else None
        finally:
            conn.close()

    def embed_record(
        self,
        record_id: str,
        backend: EmbeddingBackend,
        *,
        vector_kinds: tuple[str, ...] = ("content", "context", "alias"),
        input_template_version: str = "record-fielded-v1",
    ) -> list[StoredVector]:
        record = self.get_record(record_id)
        if record is None:
            raise KeyError(f"record does not exist: {record_id}")
        vectors = []
        for vector_kind in vector_kinds:
            input_text = self.embedding_input_for(record, vector_kind)
            if not input_text.strip():
                continue
            vectors.append(
                self.upsert_vector(
                    owner_type="record",
                    owner_id=record_id,
                    vector_kind=vector_kind,
                    input_text=input_text,
                    vector=backend.embed(input_text),
                    embedding_model=backend.model,
                    embedding_model_version=backend.model_version,
                    input_template_version=input_template_version,
                )
            )
        return vectors

    def upsert_vector(
        self,
        *,
        owner_type: str,
        owner_id: str,
        vector_kind: str,
        input_text: str,
        vector: list[float],
        embedding_model: str,
        embedding_model_version: str,
        input_template_version: str,
    ) -> StoredVector:
        clean_vector = normalize_vector(vector)
        input_hash = sha256_text(input_text)
        vector_id = stable_id(
            "vec",
            owner_type,
            owner_id,
            vector_kind,
            embedding_model,
            embedding_model_version,
            input_template_version,
            input_hash,
            length=24,
        )
        stored = StoredVector(
            id=vector_id,
            owner_type=owner_type,
            owner_id=owner_id,
            vector_kind=vector_kind,
            embedding_model=embedding_model,
            embedding_model_version=embedding_model_version,
            input_template_version=input_template_version,
            input_text=input_text,
            input_hash=input_hash,
            dimensions=len(clean_vector),
            vector=clean_vector,
            created_at=utc_now(),
        )
        conn = self.connect()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO vectors
                    (id, owner_type, owner_id, vector_kind, embedding_model,
                     embedding_model_version, input_template_version, input_text,
                     input_hash, dimensions, vector_json, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(
                        owner_type,
                        owner_id,
                        vector_kind,
                        embedding_model,
                        embedding_model_version,
                        input_template_version,
                        input_hash
                    ) DO UPDATE SET
                        id = excluded.id,
                        input_text = excluded.input_text,
                        dimensions = excluded.dimensions,
                        vector_json = excluded.vector_json,
                        created_at = excluded.created_at
                    """,
                    (
                        stored.id,
                        stored.owner_type,
                        stored.owner_id,
                        stored.vector_kind,
                        stored.embedding_model,
                        stored.embedding_model_version,
                        stored.input_template_version,
                        stored.input_text,
                        stored.input_hash,
                        stored.dimensions,
                        canonical_json(stored.vector),
                        stored.created_at,
                    ),
                )
            return stored
        finally:
            conn.close()

    def weighted_search(
        self,
        *,
        query_vectors: dict[str, list[float]],
        weights: dict[str, float],
        embedding_model: str,
        embedding_model_version: str,
        owner_type: str = "record",
        filters: dict[str, Any] | None = None,
        limit: int = 10,
        per_kind_limit: int = 200,
    ) -> list[SearchHit]:
        if not query_vectors:
            return []

        scores: dict[str, dict[str, float]] = {}
        records: dict[str, StoredRecord | None] = {}
        for vector_kind, query_vector in query_vectors.items():
            kind_hits = self.search_by_vector(
                query_vector=query_vector,
                vector_kind=vector_kind,
                embedding_model=embedding_model,
                embedding_model_version=embedding_model_version,
                owner_type=owner_type,
                filters=filters,
                limit=per_kind_limit,
            )
            for hit in kind_hits:
                scores.setdefault(hit.owner_id, {})[vector_kind] = hit.score
                records[hit.owner_id] = hit.record

        weighted_hits = []
        for owner_id, by_kind in scores.items():
            total = 0.0
            for kind, score in by_kind.items():
                total += weights.get(kind, 1.0) * score
            weighted_hits.append(
                SearchHit(
                    owner_type=owner_type,
                    owner_id=owner_id,
                    score=total,
                    scores_by_kind=dict(sorted(by_kind.items())),
                    record=records.get(owner_id),
                )
            )

        weighted_hits.sort(key=lambda hit: (-hit.score, hit.owner_id))
        return weighted_hits[:limit]

    def search_by_vector(
        self,
        *,
        query_vector: list[float],
        vector_kind: str,
        embedding_model: str,
        embedding_model_version: str,
        owner_type: str = "record",
        filters: dict[str, Any] | None = None,
        limit: int = 10,
    ) -> list[SearchHit]:
        qvec = normalize_vector(query_vector)
        conn = self.connect()
        try:
            rows = conn.execute(
                """
                SELECT v.*, r.text, r.metadata_json, r.source_ref, r.status, r.created_at AS record_created_at,
                       r.updated_at
                FROM vectors v
                LEFT JOIN records r ON r.id = v.owner_id AND v.owner_type = 'record'
                WHERE v.vector_kind = ?
                  AND v.embedding_model = ?
                  AND v.embedding_model_version = ?
                  AND v.owner_type = ?
                  AND v.dimensions = ?
                """,
                (vector_kind, embedding_model, embedding_model_version, owner_type, len(qvec)),
            ).fetchall()
            hits = []
            for row in rows:
                record = self._record_from_joined_row(row) if row["text"] is not None else None
                if record and not self._metadata_matches(record.metadata, filters or {}):
                    continue
                vec = json.loads(row["vector_json"])
                score = cosine(qvec, vec)
                hits.append(
                    SearchHit(
                        owner_type=row["owner_type"],
                        owner_id=row["owner_id"],
                        score=score,
                        scores_by_kind={vector_kind: score},
                        record=record,
                    )
                )
            hits.sort(key=lambda hit: (-hit.score, hit.owner_id))
            return hits[:limit]
        finally:
            conn.close()

    def suggest_duplicate_projection(
        self,
        *,
        embedding_model: str,
        embedding_model_version: str,
        vector_kind: str = "content",
        threshold: float = 0.92,
    ) -> str:
        rows = self._vector_rows(
            owner_type="record",
            vector_kind=vector_kind,
            embedding_model=embedding_model,
            embedding_model_version=embedding_model_version,
        )
        pairs = []
        for i, left in enumerate(rows):
            left_vec = json.loads(left["vector_json"])
            for right in rows[i + 1 :]:
                right_vec = json.loads(right["vector_json"])
                score = cosine(left_vec, right_vec)
                if score >= threshold:
                    pairs.append(
                        {
                            "left_id": left["owner_id"],
                            "right_id": right["owner_id"],
                            "score": round(score, 6),
                            "vector_kind": vector_kind,
                        }
                    )
        return self.create_projection(
            projection_type="duplicate_candidates",
            algorithm=f"pairwise_cosine:{vector_kind}:threshold={threshold}",
            source_query={
                "embedding_model": embedding_model,
                "embedding_model_version": embedding_model_version,
                "vector_kind": vector_kind,
            },
            artifact={"pairs": pairs},
            status="proposed",
        )

    def create_projection(
        self,
        *,
        projection_type: str,
        algorithm: str,
        source_query: dict[str, Any],
        artifact: dict[str, Any],
        status: str = "proposed",
    ) -> str:
        projection_id = stable_id(
            "proj",
            projection_type,
            algorithm,
            canonical_json(source_query),
            canonical_json(artifact),
            length=24,
        )
        conn = self.connect()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO projections
                    (id, projection_type, algorithm, source_query_json, artifact_json, status, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        artifact_json = excluded.artifact_json,
                        status = excluded.status
                    """,
                    (
                        projection_id,
                        projection_type,
                        algorithm,
                        canonical_json(source_query),
                        canonical_json(artifact),
                        status,
                        utc_now(),
                    ),
                )
            return projection_id
        finally:
            conn.close()

    def set_projection_status(self, projection_id: str, status: str) -> None:
        conn = self.connect()
        try:
            with conn:
                conn.execute("UPDATE projections SET status = ? WHERE id = ?", (status, projection_id))
        finally:
            conn.close()

    def add_link(
        self,
        *,
        from_owner_type: str,
        from_owner_id: str,
        relation: str,
        to_owner_type: str,
        to_owner_id: str,
        source: str,
        evidence: dict[str, Any] | None = None,
        status: str = "accepted",
    ) -> str:
        link_id = stable_id(
            "link",
            from_owner_type,
            from_owner_id,
            relation,
            to_owner_type,
            to_owner_id,
            source,
            length=24,
        )
        conn = self.connect()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO links
                    (id, from_owner_type, from_owner_id, relation, to_owner_type, to_owner_id,
                     status, source, evidence_json, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        status = excluded.status,
                        evidence_json = excluded.evidence_json
                    """,
                    (
                        link_id,
                        from_owner_type,
                        from_owner_id,
                        relation,
                        to_owner_type,
                        to_owner_id,
                        status,
                        source,
                        canonical_json(evidence or {}),
                        utc_now(),
                    ),
                )
            return link_id
        finally:
            conn.close()

    def export_snapshot(self) -> dict[str, Any]:
        conn = self.connect()
        try:
            return {
                "schema_version": SCHEMA_VERSION,
                "exported_at": utc_now(),
                "records": self._rows_as_dicts(conn, "records"),
                "vectors": self._rows_as_dicts(conn, "vectors"),
                "links": self._rows_as_dicts(conn, "links"),
                "projections": self._rows_as_dicts(conn, "projections"),
            }
        finally:
            conn.close()

    def import_snapshot(self, snapshot: dict[str, Any]) -> None:
        if snapshot.get("schema_version") != SCHEMA_VERSION:
            raise ValueError(f"unsupported snapshot schema: {snapshot.get('schema_version')}")
        self.init_schema()
        conn = self.connect()
        try:
            with conn:
                for row in snapshot.get("records", []):
                    conn.execute(
                        """
                        INSERT INTO records
                        (id, text, metadata_json, source_ref, status, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(id) DO UPDATE SET
                            text = excluded.text,
                            metadata_json = excluded.metadata_json,
                            source_ref = excluded.source_ref,
                            status = excluded.status,
                            updated_at = excluded.updated_at
                        """,
                        (
                            row["id"],
                            row["text"],
                            row["metadata_json"],
                            row.get("source_ref"),
                            row["status"],
                            row["created_at"],
                            row["updated_at"],
                        ),
                    )
                for row in snapshot.get("vectors", []):
                    conn.execute(
                        """
                        INSERT INTO vectors
                        (id, owner_type, owner_id, vector_kind, embedding_model,
                         embedding_model_version, input_template_version, input_text,
                         input_hash, dimensions, vector_json, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(id) DO UPDATE SET vector_json = excluded.vector_json
                        """,
                        (
                            row["id"],
                            row["owner_type"],
                            row["owner_id"],
                            row["vector_kind"],
                            row["embedding_model"],
                            row["embedding_model_version"],
                            row["input_template_version"],
                            row["input_text"],
                            row["input_hash"],
                            row["dimensions"],
                            row["vector_json"],
                            row["created_at"],
                        ),
                    )
                for row in snapshot.get("links", []):
                    conn.execute(
                        """
                        INSERT INTO links
                        (id, from_owner_type, from_owner_id, relation, to_owner_type, to_owner_id,
                         status, source, evidence_json, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(id) DO UPDATE SET
                            status = excluded.status,
                            evidence_json = excluded.evidence_json
                        """,
                        (
                            row["id"],
                            row["from_owner_type"],
                            row["from_owner_id"],
                            row["relation"],
                            row["to_owner_type"],
                            row["to_owner_id"],
                            row["status"],
                            row["source"],
                            row["evidence_json"],
                            row["created_at"],
                        ),
                    )
                for row in snapshot.get("projections", []):
                    conn.execute(
                        """
                        INSERT INTO projections
                        (id, projection_type, algorithm, source_query_json, artifact_json, status, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(id) DO UPDATE SET
                            artifact_json = excluded.artifact_json,
                            status = excluded.status
                        """,
                        (
                            row["id"],
                            row["projection_type"],
                            row["algorithm"],
                            row["source_query_json"],
                            row["artifact_json"],
                            row["status"],
                            row["created_at"],
                        ),
                    )
        finally:
            conn.close()

    def log_query(self, *, query_text: str | None, query_plan: dict[str, Any], result_ids: list[str]) -> str:
        query_id = stable_id("query", query_text or "", canonical_json(query_plan), canonical_json(result_ids), length=24)
        conn = self.connect()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO query_logs
                    (id, query_text, query_plan_json, result_ids_json, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO NOTHING
                    """,
                    (query_id, query_text, canonical_json(query_plan), canonical_json(result_ids), utc_now()),
                )
            return query_id
        finally:
            conn.close()

    def embedding_input_for(self, record: StoredRecord, vector_kind: str) -> str:
        metadata = record.metadata
        if vector_kind == "content":
            return record.text
        if vector_kind == "context":
            parts = [
                metadata.get("project"),
                metadata.get("container_project"),
                metadata.get("source_family"),
                metadata.get("source_agent"),
                metadata.get("source_conversation_title"),
                metadata.get("worktree"),
                record.source_ref,
                " ".join(str(tag) for tag in metadata.get("tags", []) if str(tag)),
            ]
            return " ".join(str(part) for part in parts if part)
        if vector_kind == "alias":
            parts = [
                metadata.get("title"),
                " ".join(str(item) for item in metadata.get("aliases", []) if str(item)),
                " ".join(str(item) for item in metadata.get("guard_terms", []) if str(item)),
                " ".join(str(item) for item in metadata.get("replay_match_terms", []) if str(item)),
            ]
            return " ".join(str(part) for part in parts if part)
        if vector_kind == "bundle":
            parts = [
                metadata.get("import_id"),
                metadata.get("source_conversation_title"),
                metadata.get("source_agent"),
                metadata.get("project"),
                record.source_ref,
            ]
            return " ".join(str(part) for part in parts if part)
        if vector_kind in metadata.get("embedding_inputs", {}):
            return str(metadata["embedding_inputs"][vector_kind])
        raise ValueError(f"unknown vector kind for automatic input: {vector_kind}")

    def _vector_rows(
        self,
        *,
        owner_type: str,
        vector_kind: str,
        embedding_model: str,
        embedding_model_version: str,
    ) -> list[sqlite3.Row]:
        conn = self.connect()
        try:
            return conn.execute(
                """
                SELECT * FROM vectors
                WHERE owner_type = ?
                  AND vector_kind = ?
                  AND embedding_model = ?
                  AND embedding_model_version = ?
                ORDER BY owner_id
                """,
                (owner_type, vector_kind, embedding_model, embedding_model_version),
            ).fetchall()
        finally:
            conn.close()

    def _record_from_row(self, row: sqlite3.Row) -> StoredRecord:
        return StoredRecord(
            id=row["id"],
            text=row["text"],
            metadata=json.loads(row["metadata_json"]),
            source_ref=row["source_ref"],
            status=row["status"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def _record_from_joined_row(self, row: sqlite3.Row) -> StoredRecord:
        return StoredRecord(
            id=row["owner_id"],
            text=row["text"],
            metadata=json.loads(row["metadata_json"]),
            source_ref=row["source_ref"],
            status=row["status"],
            created_at=row["record_created_at"],
            updated_at=row["updated_at"],
        )

    def _metadata_matches(self, metadata: dict[str, Any], filters: dict[str, Any]) -> bool:
        for key, expected in filters.items():
            actual = metadata.get(key)
            if isinstance(actual, list):
                if expected not in actual:
                    return False
            elif actual != expected:
                return False
        return True

    def _rows_as_dicts(self, conn: sqlite3.Connection, table: str) -> list[dict[str, Any]]:
        rows = conn.execute(f"SELECT * FROM {table} ORDER BY id").fetchall()
        return [dict(row) for row in rows]
