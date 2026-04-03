from models.messages import Message
from core.query_engine import QueryEngine
from providers.provider import EchoProvider


def test_query_engine_emits_start_message_end() -> None:
    engine = QueryEngine(EchoProvider())

    events = list(engine.run([Message(role="user", content="hello")]))

    assert [event.type for event in events] == [
        "request_start",
        "message",
        "request_end",
    ]
    assert events[1].message is not None
    assert events[1].message.content == "[echo] hello"
    assert events[-1].stop_reason == "completed"
