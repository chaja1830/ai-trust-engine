"""Project-scoped storage for claims accepted by the pipeline's evidence checker."""
import hashlib
import os
from pathlib import Path
from threading import Lock
from uuid import uuid4


def _digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _record(row, scope):
    """Reject old, malformed, or out-of-scope data at the Mem0 boundary."""
    if not isinstance(row, dict) or row.get("user_id") != scope:
        return None
    metadata = row.get("metadata")
    if not isinstance(metadata, dict):
        return None
    record = {
        "id": row.get("id"),
        "claim": row.get("memory"),
        "source_id": metadata.get("source_id"),
        "source_sha256": metadata.get("source_sha256"),
        "agent": metadata.get("agent"),
    }
    if not all(isinstance(v, str) and v.strip() for v in record.values()):
        return None
    if metadata.get("claim_sha256") != _digest(record["claim"]):
        return None
    if isinstance(metadata.get("revision_id"), str) and metadata["revision_id"]:
        record["revision_id"] = metadata["revision_id"]
    if isinstance(metadata.get("validation"), dict):
        record["validation"] = metadata["validation"]
    return record


def _validate_scope(scope):
    if not isinstance(scope, str) or not scope or scope == "*" or any(c.isspace() for c in scope):
        raise ValueError("A concrete project scope without whitespace is required")


class Mem0Store:
    def __init__(self, memory):
        self.memory = memory
        # Embedded Qdrant admits one client per path. Serialize the check/write
        # pair when multiple threads use that client.
        self._write_lock = Lock()

    @classmethod
    def local(cls, base, model, directory):
        os.environ.setdefault("MEM0_TELEMETRY", "false")
        from mem0 import Memory

        directory = Path(directory).resolve()
        directory.mkdir(parents=True, exist_ok=True)
        config = {
            "vector_store": {
                "provider": "qdrant",
                "config": {
                    "collection_name": "trust_engine",
                    "path": str(directory / "qdrant"),
                    "on_disk": True,
                    "embedding_model_dims": 768,
                },
            },
            "llm": {
                "provider": "ollama",
                "config": {"model": model, "temperature": 0, "ollama_base_url": base},
            },
            "embedder": {
                "provider": "ollama",
                "config": {"model": "nomic-embed-text", "ollama_base_url": base, "embedding_dims": 768},
            },
            "history_db_path": str(directory / "history.db"),
        }
        return cls(Memory.from_config(config))

    def get_verified(self, scope, memory_id, documents):
        """Check project ownership and source revision on actual backend read-back."""
        _validate_scope(scope)
        record = _record(self.memory.get(memory_id), scope)
        if record is None:
            return None
        document = documents.get(record["source_id"])
        if not isinstance(document, str) or _digest(document) != record["source_sha256"]:
            return None
        return record

    def search_verified(self, scope, query, documents):
        """Rank facts only from the supplied project's current evidence revisions."""
        _validate_scope(scope)
        revisions = {source: _digest(document) for source, document in documents.items()}
        if not revisions:
            return []
        hashes = sorted(set(revisions.values()))
        filters = {"user_id": scope, "source_sha256": hashes[0] if len(hashes) == 1 else {"in": hashes}}
        result = self.memory.search(query, filters=filters, top_k=5)
        records = []
        for row in result["results"]:
            record = _record(row, scope)
            if record and revisions.get(record["source_id"]) == record["source_sha256"]:
                records.append(record)
        return records

    def upsert_verified(self, scope, claim, source_id, agent, document, *, replaces=None, validation=None,
                        expected_source_sha256=None, expected_revision_id=None):
        """Persist caller-verified text verbatim, or explicitly correct a prior ID."""
        _validate_scope(scope)
        if not all(isinstance(v, str) and v.strip() for v in (claim, source_id, agent, document)):
            raise ValueError("A claim, source ID, source document and writer are required")
        metadata = {
            "source_id": source_id,
            "source_sha256": _digest(document),
            "claim_sha256": _digest(claim),
            "agent": agent,
            "revision_id": uuid4().hex,
        }
        if validation is not None:
            metadata["validation"] = validation
        documents = {source_id: document}
        with self._write_lock:
            if replaces is not None:
                prior = _record(self.memory.get(replaces), scope)
                if prior is None or prior["source_id"] != source_id:
                    raise ValueError("Replacement must reference a memory in the same project and source")
                if (prior["claim"] == claim and prior["source_sha256"] == metadata["source_sha256"]
                        and (validation is None or "validation" in prior)):
                    return prior
                source_changed = (expected_source_sha256 is not None
                                  and prior["source_sha256"] != expected_source_sha256)
                revision_changed = (expected_revision_id is not None
                                    and prior.get("revision_id", "") != expected_revision_id)
                if source_changed or revision_changed:
                    raise ValueError("Replacement source changed after review")
                self.memory.update(replaces, text=claim, metadata=metadata)
                memory_id = replaces
            else:
                filters = {key: metadata[key] for key in ("source_id", "source_sha256", "claim_sha256")}
                matches = self.memory.get_all(filters={"user_id": scope, **filters}, top_k=1)
                for row in matches["results"]:
                    existing = _record(row, scope)
                    if (existing and existing["claim"] == claim and existing["source_id"] == source_id
                            and existing["source_sha256"] == metadata["source_sha256"]):
                        if validation is not None and "validation" not in existing:
                            self.memory.update(existing["id"], text=claim, metadata=metadata)
                            existing = self.get_verified(scope, existing["id"], documents)
                            if existing is None or "validation" not in existing:
                                raise RuntimeError("Memory validation provenance was not saved")
                        return existing
                result = self.memory.add(claim, user_id=scope, metadata=metadata, infer=False)
                rows = result["results"]
                if len(rows) != 1 or not rows[0].get("id"):
                    raise RuntimeError("Mem0 did not return exactly one persisted memory ID")
                memory_id = rows[0]["id"]
            persisted = self.get_verified(scope, memory_id, documents)
            if not persisted or persisted["claim"] != claim or persisted["agent"] != agent:
                raise RuntimeError("Mem0 read-back failed to confirm the verified claim and writer")
            return persisted
