from fastapi.testclient import TestClient

from app.main import app
from app.ai import assistant


def test_unauthorized_assistant_request_never_calls_gemini(monkeypatch):
    provider_calls = []

    def fake_provider_call(*args, **kwargs):
        provider_calls.append((args, kwargs))
        raise AssertionError("Provider must not be called for an unauthorized request")

    monkeypatch.setattr(assistant.httpx, "post", fake_provider_call)

    with TestClient(app) as test_client:
        response = test_client.post(
            "/ai/assistant/chat",
            json={"question": "Summarize my spending"},
        )

    assert response.status_code in (401, 403)
    assert provider_calls == []
