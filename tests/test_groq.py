from types import SimpleNamespace

from app.schemas.interview import QuestionGeneration
from app.services.groq_service import GroqService


def test_chat_json_retries_invalid_provider_response(monkeypatch):
    service = GroqService()
    calls = 0

    def create(**_):
        nonlocal calls
        calls += 1
        content = (
            "not json"
            if calls == 1
            else '{"question": "Tell me about your Python experience.", "topic": "Python"}'
        )
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
        )

    client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=create))
    )
    monkeypatch.setattr(service, "_client", lambda: client)

    output = service.chat_json("system", "user", QuestionGeneration)

    assert calls == 2
    assert output.question == "Tell me about your Python experience."
