from pathlib import Path

from models.messages import Message
from session.history_store import SessionHistoryStore


def test_history_store_append_and_load(tmp_path: Path) -> None:
    store = SessionHistoryStore(tmp_path / "sessions")
    session_id = "session-1"
    store.append(session_id, Message(role="user", content="hello"))
    store.append(session_id, Message(role="assistant", content="world"))

    messages = store.load(session_id)

    assert [message.role for message in messages] == ["user", "assistant"]
    assert [message.content for message in messages] == ["hello", "world"]
