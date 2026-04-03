from __future__ import annotations

import json
from pathlib import Path
from uuid import uuid4

from models.messages import Message, SessionRecord


class SessionHistoryStore:
    def __init__(self, root: Path) -> None:
        self.root = root

    def create_session_id(self) -> str:
        return str(uuid4())

    def get_session_path(self, session_id: str) -> Path:
        return self.root / f"{session_id}.jsonl"

    def append(self, session_id: str, message: Message) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        record = SessionRecord(session_id=session_id, message=message)
        with self.get_session_path(session_id).open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record.model_dump(mode="json"), ensure_ascii=False))
            handle.write("\n")

    def latest_session_id(self) -> str | None:
        """Return the session ID of the most recently modified session file."""
        if not self.root.exists():
            return None
        files = list(self.root.glob("*.jsonl"))
        if not files:
            return None
        latest = max(files, key=lambda f: f.stat().st_mtime)
        return latest.stem

    def load(self, session_id: str) -> list[Message]:
        path = self.get_session_path(session_id)
        if not path.exists():
            return []
        messages: list[Message] = []
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                payload = SessionRecord.model_validate_json(line)
                messages.append(payload.message)
        return messages
