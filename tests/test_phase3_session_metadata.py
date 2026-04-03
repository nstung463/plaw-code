"""Tests for Phase 3 — session metadata model and store."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest

from session.metadata import SessionMetadata
from session.metadata_store import SessionMetadataStore


# ------------------------------------------------------------------ #
# SessionMetadata model                                                #
# ------------------------------------------------------------------ #

class TestSessionMetadata:
    def test_to_dict_round_trip(self):
        now = datetime(2026, 4, 3, 12, 0, 0)
        meta = SessionMetadata(
            session_id="abc-123",
            title="My Session",
            tags=["python", "testing"],
            created_at=now,
            updated_at=now,
            message_count=5,
            total_tokens=1000,
        )
        d = meta.to_dict()
        restored = SessionMetadata.from_dict(d)

        assert restored.session_id == "abc-123"
        assert restored.title == "My Session"
        assert restored.tags == ["python", "testing"]
        assert restored.message_count == 5
        assert restored.total_tokens == 1000
        assert restored.created_at == now

    def test_from_dict_handles_missing_optionals(self):
        d = {
            "session_id": "xyz",
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
        }
        meta = SessionMetadata.from_dict(d)
        assert meta.title is None
        assert meta.tags == []
        assert meta.message_count == 0

    def test_default_factory(self):
        meta = SessionMetadata(session_id="s1")
        assert meta.tags == []
        assert meta.message_count == 0
        assert meta.total_tokens == 0
        assert meta.title is None


# ------------------------------------------------------------------ #
# SessionMetadataStore                                                 #
# ------------------------------------------------------------------ #

class TestSessionMetadataStore:
    def test_save_and_load(self, tmp_path: Path):
        store = SessionMetadataStore(tmp_path)
        meta = SessionMetadata(
            session_id="s1",
            title="Test",
            tags=["a"],
            message_count=3,
        )
        store.save(meta)

        loaded = store.load("s1")
        assert loaded is not None
        assert loaded.session_id == "s1"
        assert loaded.title == "Test"
        assert "a" in loaded.tags
        assert loaded.message_count == 3

    def test_load_missing_returns_none(self, tmp_path: Path):
        store = SessionMetadataStore(tmp_path)
        assert store.load("nonexistent") is None

    def test_get_or_create_creates_new(self, tmp_path: Path):
        store = SessionMetadataStore(tmp_path)
        meta = store.get_or_create("new-session")
        assert meta.session_id == "new-session"
        # Should be persisted
        assert store.load("new-session") is not None

    def test_get_or_create_returns_existing(self, tmp_path: Path):
        store = SessionMetadataStore(tmp_path)
        store.save(SessionMetadata(session_id="s1", title="Existing"))
        meta = store.get_or_create("s1")
        assert meta.title == "Existing"

    def test_delete_removes_file(self, tmp_path: Path):
        store = SessionMetadataStore(tmp_path)
        store.save(SessionMetadata(session_id="s1"))
        assert store.delete("s1") is True
        assert store.load("s1") is None

    def test_delete_missing_returns_false(self, tmp_path: Path):
        store = SessionMetadataStore(tmp_path)
        assert store.delete("nonexistent") is False

    def test_list_all_sorted_by_updated_at(self, tmp_path: Path):
        store = SessionMetadataStore(tmp_path)
        t1 = datetime(2026, 1, 1)
        t2 = datetime(2026, 6, 1)
        store.save(SessionMetadata(session_id="old", updated_at=t1, created_at=t1))
        store.save(SessionMetadata(session_id="new", updated_at=t2, created_at=t2))

        sessions = store.list_all()
        assert sessions[0].session_id == "new"
        assert sessions[1].session_id == "old"

    def test_search_by_title(self, tmp_path: Path):
        store = SessionMetadataStore(tmp_path)
        store.save(SessionMetadata(session_id="s1", title="Python Project"))
        store.save(SessionMetadata(session_id="s2", title="JavaScript Project"))
        store.save(SessionMetadata(session_id="s3", title="Python CLI"))

        results = store.search(query="Python")
        ids = [r.session_id for r in results]
        assert "s1" in ids
        assert "s3" in ids
        assert "s2" not in ids

    def test_search_by_tags(self, tmp_path: Path):
        store = SessionMetadataStore(tmp_path)
        store.save(SessionMetadata(session_id="s1", tags=["python", "web"]))
        store.save(SessionMetadata(session_id="s2", tags=["python", "cli"]))
        store.save(SessionMetadata(session_id="s3", tags=["javascript"]))

        results = store.search(tags=["python"])
        ids = [r.session_id for r in results]
        assert "s1" in ids
        assert "s2" in ids
        assert "s3" not in ids

    def test_search_by_title_and_tags(self, tmp_path: Path):
        store = SessionMetadataStore(tmp_path)
        store.save(SessionMetadata(session_id="s1", title="Project A", tags=["python"]))
        store.save(SessionMetadata(session_id="s2", title="Project B", tags=["python"]))
        store.save(SessionMetadata(session_id="s3", title="Project A", tags=["js"]))

        results = store.search(query="Project A", tags=["python"])
        ids = [r.session_id for r in results]
        assert "s1" in ids
        assert "s2" not in ids
        assert "s3" not in ids

    def test_rename(self, tmp_path: Path):
        store = SessionMetadataStore(tmp_path)
        store.save(SessionMetadata(session_id="s1", title="Old"))
        store.rename("s1", "New Title")
        meta = store.load("s1")
        assert meta is not None
        assert meta.title == "New Title"

    def test_add_tags(self, tmp_path: Path):
        store = SessionMetadataStore(tmp_path)
        store.save(SessionMetadata(session_id="s1", tags=["existing"]))
        store.add_tags("s1", ["new-tag", "another"])
        meta = store.load("s1")
        assert meta is not None
        assert "existing" in meta.tags
        assert "new-tag" in meta.tags
        assert "another" in meta.tags

    def test_add_tags_no_duplicates(self, tmp_path: Path):
        store = SessionMetadataStore(tmp_path)
        store.save(SessionMetadata(session_id="s1", tags=["dup"]))
        store.add_tags("s1", ["dup"])
        meta = store.load("s1")
        assert meta is not None
        assert meta.tags.count("dup") == 1

    def test_increment_messages(self, tmp_path: Path):
        store = SessionMetadataStore(tmp_path)
        store.save(SessionMetadata(session_id="s1", message_count=3))
        store.increment_messages("s1", 2)
        meta = store.load("s1")
        assert meta is not None
        assert meta.message_count == 5

    def test_update_tokens(self, tmp_path: Path):
        store = SessionMetadataStore(tmp_path)
        store.save(SessionMetadata(session_id="s1", total_tokens=100))
        store.update_tokens("s1", 500)
        meta = store.load("s1")
        assert meta is not None
        assert meta.total_tokens == 500
