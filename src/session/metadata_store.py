"""Session metadata store: persist, query, and search session metadata."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from session.metadata import SessionMetadata


class SessionMetadataStore:
    """Persist and query session metadata as JSON files.

    Each session gets a ``<session_id>.json`` file under *metadata_dir*.
    """

    def __init__(self, metadata_dir: Path) -> None:
        self.metadata_dir = metadata_dir
        self.metadata_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, session_id: str) -> Path:
        return self.metadata_dir / f"{session_id}.json"

    # ------------------------------------------------------------------ #
    # CRUD                                                                 #
    # ------------------------------------------------------------------ #

    def save(self, metadata: SessionMetadata) -> None:
        metadata.updated_at = datetime.now()
        self._path(metadata.session_id).write_text(
            json.dumps(metadata.to_dict(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def load(self, session_id: str) -> SessionMetadata | None:
        path = self._path(session_id)
        if not path.exists():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return SessionMetadata.from_dict(data)
        except Exception:
            return None

    def get_or_create(self, session_id: str) -> SessionMetadata:
        existing = self.load(session_id)
        if existing is not None:
            return existing
        meta = SessionMetadata(session_id=session_id)
        self.save(meta)
        return meta

    def delete(self, session_id: str) -> bool:
        path = self._path(session_id)
        if path.exists():
            path.unlink()
            return True
        return False

    # ------------------------------------------------------------------ #
    # Listing & search                                                     #
    # ------------------------------------------------------------------ #

    def list_all(self) -> list[SessionMetadata]:
        """Return all sessions sorted by updated_at desc."""
        results: list[SessionMetadata] = []
        for path in self.metadata_dir.glob("*.json"):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                results.append(SessionMetadata.from_dict(data))
            except Exception:
                continue
        results.sort(key=lambda m: m.updated_at, reverse=True)
        return results

    def search(
        self,
        query: str | None = None,
        tags: list[str] | None = None,
    ) -> list[SessionMetadata]:
        """Filter sessions by title substring and/or tags."""
        results: list[SessionMetadata] = []
        for meta in self.list_all():
            if query:
                title = meta.title or ""
                if query.lower() not in title.lower():
                    continue
            if tags:
                if not any(t in meta.tags for t in tags):
                    continue
            results.append(meta)
        return results

    # ------------------------------------------------------------------ #
    # Mutation helpers                                                     #
    # ------------------------------------------------------------------ #

    def rename(self, session_id: str, title: str) -> SessionMetadata | None:
        meta = self.get_or_create(session_id)
        meta.title = title
        self.save(meta)
        return meta

    def add_tags(self, session_id: str, new_tags: list[str]) -> SessionMetadata | None:
        meta = self.get_or_create(session_id)
        for tag in new_tags:
            if tag not in meta.tags:
                meta.tags.append(tag)
        self.save(meta)
        return meta

    def increment_messages(self, session_id: str, count: int = 1) -> None:
        meta = self.get_or_create(session_id)
        meta.message_count += count
        self.save(meta)

    def update_tokens(self, session_id: str, tokens: int) -> None:
        meta = self.get_or_create(session_id)
        meta.total_tokens = tokens
        self.save(meta)
