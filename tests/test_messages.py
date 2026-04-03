from models.messages import Message, SessionRecord


def test_message_round_trip_json() -> None:
    message = Message(role="user", content="hello")
    record = SessionRecord(session_id="abc", message=message)

    encoded = record.model_dump_json()
    decoded = SessionRecord.model_validate_json(encoded)

    assert decoded.session_id == "abc"
    assert decoded.message.role == "user"
    assert decoded.message.content == "hello"
