"""Adapter contract tests. Live coverage belongs to the integration runner."""
import unittest
from copy import deepcopy

from trust_engine.memory import Mem0Store


class MemoryDouble:
    def __init__(self):
        self.rows = {}

    def get(self, memory_id):
        return deepcopy(self.rows.get(memory_id))

    def get_all(self, *, filters, top_k):
        rows = []
        for row in self.rows.values():
            fields = {**row["metadata"], "user_id": row["user_id"]}
            if all(fields.get(k) == v for k, v in filters.items()):
                rows.append(deepcopy(row))
        return {"results": rows[:top_k]}

    def search(self, query, *, filters, top_k):
        # Return even irrelevant/out-of-scope entries to exercise adapter checks.
        return {"results": list(map(deepcopy, self.rows.values()))}

    def add(self, claim, *, user_id, metadata, infer):
        if infer:
            raise AssertionError("Claim text must not be rewritten")
        memory_id = str(len(self.rows) + 1)
        self.rows[memory_id] = {"memory": claim, "id": memory_id, "user_id": user_id, "metadata": metadata}
        return {"results": [{"id": memory_id}]}

    def update(self, memory_id, *, text, metadata):
        self.rows[memory_id].update(memory=text, metadata=metadata)


class VerifiedMemoryTests(unittest.TestCase):
    def setUp(self):
        self.store = Mem0Store(MemoryDouble())
        self.docs = {"d": "A shipment is due Friday."}
        self.first = self.store.upsert_verified("p", "Due Friday.", "d", "A", self.docs["d"])

    def test_retry_keeps_id_and_originating_agent(self):
        same = self.store.upsert_verified("p", "Due Friday.", "d", "B", self.docs["d"])
        self.assertEqual(self.first, same)
        self.assertEqual(1, len(self.store.memory.rows))

    def test_correct_and_read_from_same_project_only(self):
        revised = {"d": "A shipment is now due Tuesday."}
        self.assertEqual([], self.store.search_verified("p", "due date", revised))
        self.assertIsNone(self.store.get_verified("other", self.first["id"], self.docs))
        for scope, source in (("other", "d"), ("p", "wrong_source")):
            with self.assertRaises(ValueError):
                self.store.upsert_verified(scope, "Due Tuesday.", source, "B", revised["d"], replaces=self.first["id"])
        changed = self.store.upsert_verified("p", "Due Tuesday.", "d", "B", revised["d"], replaces=self.first["id"])
        self.assertEqual(self.first["id"], changed["id"])
        self.assertEqual([changed], self.store.search_verified("p", "due date", revised))
        self.assertIsNone(self.store.get_verified("p", changed["id"], self.docs))
        self.assertEqual([], self.store.search_verified("other", "due date", revised))

    def test_late_replay_cannot_overwrite_a_newer_document_revision(self):
        first_revision = {"replaces": self.first["id"], "expected_source_sha256": self.first["source_sha256"]}
        tuesday = self.store.upsert_verified("p", "Due Tuesday.", "d", "B", "Due Tuesday.", **first_revision)
        replay = self.store.upsert_verified("p", "Due Tuesday.", "d", "B", "Due Tuesday.", **first_revision)
        self.assertEqual(tuesday, replay)
        self.store.upsert_verified("p", "Due Thursday.", "d", "C", "Due Thursday.",
                                   replaces=tuesday["id"], expected_source_sha256=tuesday["source_sha256"])
        with self.assertRaisesRegex(ValueError, "changed after review"):
            self.store.upsert_verified("p", "Due Tuesday.", "d", "B", "Due Tuesday.", **first_revision)
        current = self.store.get_verified("p", self.first["id"], {"d": "Due Thursday."})
        self.assertEqual(current["claim"], "Due Thursday.")

    def test_late_replay_is_rejected_even_after_document_reverts_to_identical_text(self):
        friday = self.docs["d"]
        thursday = "A shipment is due Thursday."
        tuesday = "A shipment is due Tuesday."
        memory_id = self.first["id"]
        original = {"replaces": memory_id, "expected_source_sha256": self.first["source_sha256"],
                    "expected_revision_id": self.first["revision_id"]}
        newer = self.store.upsert_verified("p", "Due Thursday.", "d", "B", thursday, **original)
        self.store.upsert_verified("p", "Due Friday.", "d", "C", friday,
                                   replaces=memory_id, expected_source_sha256=newer["source_sha256"],
                                   expected_revision_id=newer["revision_id"])
        with self.assertRaisesRegex(ValueError, "changed after review"):
            self.store.upsert_verified("p", "Due Tuesday.", "d", "B", tuesday, **original)
        self.assertEqual(self.store.get_verified("p", memory_id, self.docs)["claim"], "Due Friday.")

    def test_older_unversioned_memory_and_untracked_text_changes_are_hidden(self):
        backend = self.store.memory
        backend.add("Legacy fact.", user_id="p", metadata={"source_id": "d", "agent": "A"}, infer=False)
        backend.rows[self.first["id"]]["memory"] = "Unverified replacement."
        self.assertEqual([], self.store.search_verified("p", "due date", self.docs))

    def test_storage_error_is_not_reported_as_a_verified_write(self):
        self.store.memory.get = lambda _: None
        with self.assertRaisesRegex(RuntimeError, "read-back"):
            self.store.upsert_verified("p", "Another fact.", "d", "A", self.docs["d"])


if __name__ == "__main__":
    unittest.main()
