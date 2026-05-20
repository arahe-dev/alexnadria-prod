from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ivy_agent_demo.portable_embedding_db import HashEmbeddingBackend, SQLitePortableEmbeddingStore


class PortableEmbeddingDbTests(unittest.TestCase):
    def make_store(self) -> tuple[SQLitePortableEmbeddingStore, HashEmbeddingBackend]:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        store = SQLitePortableEmbeddingStore(Path(tmp.name) / "embeddings.sqlite3")
        store.init_schema()
        return store, HashEmbeddingBackend(dimensions=64)

    def seed_records(self, store: SQLitePortableEmbeddingStore, backend: HashEmbeddingBackend) -> None:
        store.upsert_record(
            "alexandria_neuron_feedback",
            "User disliked the current neuron map and wants a better visual memory map.",
            metadata={
                "project": "alexandria",
                "container_project": "ivy",
                "source_family": "workflow_trace",
                "source_agent": "codex",
                "source_conversation_title": "Alexandria neuron map workbench",
                "tags": ["alexandria", "neuron-map", "ux"],
                "aliases": ["neuron map dissatisfaction", "visual memory map feedback"],
            },
        )
        store.upsert_record(
            "ivy_qwen_benchmark",
            "Qwen local llama.cpp benchmark used Q4_K_M hot session cache measurements.",
            metadata={
                "project": "ivy",
                "container_project": "ivy",
                "source_family": "benchmark_artifact",
                "source_agent": "codex",
                "source_conversation_title": "IVY Qwen benchmark",
                "tags": ["ivy", "qwen", "benchmark"],
                "aliases": ["qwen hot cache benchmark", "llama.cpp q4km result"],
            },
        )
        store.embed_record("alexandria_neuron_feedback", backend)
        store.embed_record("ivy_qwen_benchmark", backend)

    def test_weighted_content_and_context_search(self) -> None:
        store, backend = self.make_store()
        self.seed_records(store, backend)

        hits = store.weighted_search(
            query_vectors={
                "content": backend.embed("visual neuron memory map feedback"),
                "context": backend.embed("alexandria inside ivy codex workbench"),
            },
            weights={"content": 0.75, "context": 0.25},
            embedding_model=backend.model,
            embedding_model_version=backend.model_version,
            limit=2,
        )

        self.assertEqual(hits[0].owner_id, "alexandria_neuron_feedback")
        self.assertIn("content", hits[0].scores_by_kind)
        self.assertIn("context", hits[0].scores_by_kind)

    def test_metadata_filters_are_hard_constraints(self) -> None:
        store, backend = self.make_store()
        self.seed_records(store, backend)

        hits = store.weighted_search(
            query_vectors={"content": backend.embed("visual neuron memory map feedback")},
            weights={"content": 1.0},
            embedding_model=backend.model,
            embedding_model_version=backend.model_version,
            filters={"project": "ivy"},
            limit=5,
        )

        self.assertEqual([hit.owner_id for hit in hits], ["ivy_qwen_benchmark"])

    def test_snapshot_round_trip_preserves_vectors(self) -> None:
        store, backend = self.make_store()
        self.seed_records(store, backend)
        snapshot = store.export_snapshot()

        clone, _ = self.make_store()
        clone.import_snapshot(snapshot)
        hits = clone.weighted_search(
            query_vectors={"alias": backend.embed("qwen hot cache benchmark")},
            weights={"alias": 1.0},
            embedding_model=backend.model,
            embedding_model_version=backend.model_version,
            limit=1,
        )

        self.assertEqual(hits[0].owner_id, "ivy_qwen_benchmark")

    def test_duplicate_projection_is_proposed_not_linked(self) -> None:
        store, backend = self.make_store()
        store.upsert_record("one", "Alexandria embedding database plan", metadata={"project": "alexandria"})
        store.upsert_record("two", "Alexandria embedding database plan", metadata={"project": "alexandria"})
        store.embed_record("one", backend, vector_kinds=("content",))
        store.embed_record("two", backend, vector_kinds=("content",))

        projection_id = store.suggest_duplicate_projection(
            embedding_model=backend.model,
            embedding_model_version=backend.model_version,
            threshold=0.99,
        )
        snapshot = store.export_snapshot()

        projection = [row for row in snapshot["projections"] if row["id"] == projection_id][0]
        self.assertEqual(projection["status"], "proposed")
        self.assertEqual(snapshot["links"], [])


if __name__ == "__main__":
    unittest.main()
