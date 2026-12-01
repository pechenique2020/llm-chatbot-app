from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from llm_chatbot_app.adapters.api.http_api import create_app
from llm_chatbot_app.adapters.llm_client import LangChainLLMGateway, OpenAILLMGateway
from llm_chatbot_app.domain.model.chat import ChatRequest


class FakeModelCatalog:
    async def list_models(self) -> list[str]:
        return ["gpt-4.1-mini", "gpt-4o-mini"]


class FakeLLMGateway:
    def __init__(self) -> None:
        self.request: ChatRequest | None = None

    async def complete(self, request: ChatRequest) -> str:
        self.request = request
        return "A text response"


class FakeStreamingLLMGateway(FakeLLMGateway):
    async def stream(self, request: ChatRequest):
        self.request = request
        yield "A streamed "
        yield "response"


def test_chat_returns_plain_text_and_passes_parameters() -> None:
    gateway = FakeLLMGateway()
    client = TestClient(create_app(gateway, gateway, FakeModelCatalog()))

    response = client.post(
        "/chat",
        json={
            "prompt": "What is hexagonal architecture?",
            "model": "test-model",
            "max_completion_tokens": 25,
            "temperature": 0.4,
        },
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert response.text == "A text response"
    assert gateway.request is not None
    assert gateway.request.prompt == "What is hexagonal architecture?"
    assert gateway.request.model == "test-model"
    assert gateway.request.max_completion_tokens == 25
    assert gateway.request.temperature == 0.4


def test_chat_stream_returns_text_deltas_and_passes_parameters() -> None:
    streaming_gateway = FakeStreamingLLMGateway()
    client = TestClient(
        create_app(
            FakeLLMGateway(),
            FakeLLMGateway(),
            FakeModelCatalog(),
            streaming_gateway=streaming_gateway,
        )
    )

    response = client.post(
        "/chat/stream",
        json={
            "prompt": "Explain streaming",
            "model": "test-model",
            "max_completion_tokens": 25,
            "temperature": 0.4,
        },
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert response.headers["cache-control"] == "no-cache"
    assert response.text == "A streamed response"
    assert streaming_gateway.request == ChatRequest(
        prompt="Explain streaming",
        model="test-model",
        max_completion_tokens=25,
        temperature=0.4,
    )


def test_chat_stream_returns_service_unavailable_without_streaming_support() -> None:
    client = TestClient(create_app(FakeLLMGateway(), FakeLLMGateway(), FakeModelCatalog()))

    response = client.post(
        "/chat/stream",
        json={"prompt": "Hello", "model": "test-model"},
    )

    assert response.status_code == 503
    assert response.json() == {"detail": "Streaming is not supported by this LLM provider"}


def test_chat_rejects_invalid_temperature() -> None:
    gateway = FakeLLMGateway()
    client = TestClient(create_app(gateway, gateway, FakeModelCatalog()))

    response = client.post("/chat", json={"prompt": "Hello", "temperature": 3})

    assert response.status_code == 422


def test_langchain_returns_question_and_answer_and_uses_requested_defaults() -> None:
    gateway = FakeLLMGateway()
    client = TestClient(create_app(FakeLLMGateway(), gateway, FakeModelCatalog()))

    response = client.post(
        "/langchain",
        json={"question": "What is hexagonal architecture?"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "question": "What is hexagonal architecture?",
        "answer": "A text response",
    }
    assert gateway.request is not None
    assert gateway.request.prompt == "What is hexagonal architecture?"
    assert gateway.request.model == "gpt-4.1-mini"
    assert gateway.request.temperature == 0.7


def test_langchain_rejects_empty_question() -> None:
    gateway = FakeLLMGateway()
    client = TestClient(create_app(gateway, gateway, FakeModelCatalog()))

    response = client.post("/langchain", json={"question": ""})

    assert response.status_code == 422


def test_models_returns_sorted_available_model_ids() -> None:
    client = TestClient(create_app(FakeLLMGateway(), FakeLLMGateway(), FakeModelCatalog()))

    response = client.get("/models")

    assert response.status_code == 200
    assert response.json() == {"models": ["gpt-4.1-mini", "gpt-4o-mini"]}


def test_models_excludes_configured_model_ids() -> None:
    class ModelCatalogWithExcludedModels:
        async def list_models(self) -> list[str]:
            return [
                "gpt-image-2",
                "gpt-4o-mini",
                "text-embedding-3-small",
                "gpt-realtime-1.5",
                "gpt-4.1-mini",
            ]

    client = TestClient(
        create_app(FakeLLMGateway(), FakeLLMGateway(), ModelCatalogWithExcludedModels())
    )

    response = client.get("/models")

    assert response.status_code == 200
    assert response.json() == {"models": ["gpt-4o-mini", "gpt-4.1-mini"]}


def test_models_returns_service_unavailable_when_catalog_fails() -> None:
    class FailedModelCatalog:
        async def list_models(self) -> list[str]:
            raise RuntimeError("The LLM provider request failed")

    client = TestClient(create_app(FakeLLMGateway(), FakeLLMGateway(), FailedModelCatalog()))

    response = client.get("/models")

    assert response.status_code == 503
    assert response.json() == {"detail": "The LLM provider request failed"}


@pytest.mark.asyncio
async def test_missing_litellm_configuration_returns_clear_error(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("LITELLM_API_KEY", raising=False)
    monkeypatch.delenv("LITELLM_BASE_URL", raising=False)
    gateway = OpenAILLMGateway()

    with pytest.raises(RuntimeError, match="LITELLM_API_KEY is not configured"):
        await gateway.complete(ChatRequest(prompt="Hello"))


@pytest.mark.asyncio
async def test_openai_gateway_lists_sorted_models_from_configured_provider(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeModels:
        async def list(self) -> object:
            return type(
                "ModelList",
                (),
                {
                    "data": [
                        type("Model", (), {"id": "z-model"})(),
                        type("Model", (), {"id": "a-model"})(),
                    ]
                },
            )()

    class FakeAsyncOpenAI:
        def __init__(self, *, api_key: str, base_url: str) -> None:
            assert api_key == "test-key"
            assert base_url == "https://litellm.example/v1"
            self.models = FakeModels()

        async def __aenter__(self) -> "FakeAsyncOpenAI":
            return self

        async def __aexit__(self, *args: object) -> None:
            return None

    monkeypatch.setattr("llm_chatbot_app.adapters.llm_client.openai_llm.AsyncOpenAI", FakeAsyncOpenAI)
    gateway = OpenAILLMGateway(api_key="test-key", proxy_root="https://litellm.example/v1")

    assert await gateway.list_models() == ["a-model", "z-model"]


@pytest.mark.asyncio
async def test_openai_gateway_streams_text_deltas(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeResponseStream:
        async def __aenter__(self) -> "FakeResponseStream":
            return self

        async def __aexit__(self, *args: object) -> None:
            return None

        def __aiter__(self):
            async def events():
                yield type("Event", (), {"type": "response.output_text.delta", "delta": "Hello "})()
                yield type("Event", (), {"type": "response.output_text.delta", "delta": "world"})()
                yield type("Event", (), {"type": "response.completed"})()

            return events()

    class FakeResponses:
        def stream(self, **kwargs: object) -> FakeResponseStream:
            assert kwargs == {
                "model": "test-model",
                "instructions": "You are a helpful assistant. Please provide a response to the user's prompt.",
                "input": "Hello",
                "max_output_tokens": 42,
                "temperature": 0.5,
            }
            return FakeResponseStream()

    class FakeAsyncOpenAI:
        def __init__(self, *, api_key: str, base_url: str) -> None:
            assert api_key == "test-key"
            assert base_url == "https://litellm.example/v1"
            self.responses = FakeResponses()

        async def __aenter__(self) -> "FakeAsyncOpenAI":
            return self

        async def __aexit__(self, *args: object) -> None:
            return None

    monkeypatch.setattr("llm_chatbot_app.adapters.llm_client.openai_llm.AsyncOpenAI", FakeAsyncOpenAI)
    gateway = OpenAILLMGateway(api_key="test-key", proxy_root="https://litellm.example/v1")
    chunks = [
        chunk
        async for chunk in gateway.stream(
            ChatRequest(
                prompt="Hello",
                model="test-model",
                max_completion_tokens=42,
                temperature=0.5,
            )
        )
    ]

    assert chunks == ["Hello ", "world"]


def test_gateway_loads_litellm_configuration_from_dotenv(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("LITELLM_API_KEY", raising=False)
    monkeypatch.delenv("LITELLM_BASE_URL", raising=False)
    (tmp_path / ".env").write_text(
        "LITELLM_API_KEY=test-key\nLITELLM_BASE_URL=https://litellm.example/v1\n"
    )

    gateway = OpenAILLMGateway()

    assert gateway._api_key == "test-key"
    assert gateway._proxy_root == "https://litellm.example/v1"


@pytest.mark.asyncio
async def test_gateway_uses_async_client_with_configured_litellm(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeResponses:
        async def create(self, **kwargs: str) -> object:
            assert kwargs == {
                "model": "test-model",
                "instructions": "You are a helpful assistant. Please provide a response to the user's prompt.",
                "input": "Hello",
            }
            return type("Response", (), {"output_text": "A text response"})()

    class FakeAsyncOpenAI:
        def __init__(self, *, api_key: str, base_url: str) -> None:
            assert api_key == "test-key"
            assert base_url == "https://litellm.example/v1"
            self.responses = FakeResponses()

        async def __aenter__(self) -> "FakeAsyncOpenAI":
            return self

        async def __aexit__(self, *args: object) -> None:
            return None

    monkeypatch.setattr("llm_chatbot_app.adapters.llm_client.openai_llm.AsyncOpenAI", FakeAsyncOpenAI)
    gateway = OpenAILLMGateway(api_key="test-key", proxy_root="https://litellm.example/v1")

    assert await gateway.complete(ChatRequest(prompt="Hello", model="test-model")) == "A text response"


@pytest.mark.asyncio
async def test_langchain_gateway_uses_prompt_and_model_configuration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    invocations: list[dict[str, str]] = []

    class FakeChain:
        async def ainvoke(self, values: dict[str, str]) -> object:
            invocations.append(values)
            return type("Response", (), {"content": "A clear answer"})()

    class FakePrompt:
        def __or__(self, llm: object) -> FakeChain:
            return FakeChain()

    def fake_from_template(template: str) -> FakePrompt:
        assert template == "Answer the following question clearly:\n\n{question}"
        return FakePrompt()

    def fake_chat_openai(**kwargs: object) -> object:
        assert kwargs == {
            "model": "gpt-6-luna",
            "temperature": 0.7,
            "api_key": "test-key",
            "base_url": "https://litellm.example/v1",
        }
        return object()

    monkeypatch.setattr(
        "llm_chatbot_app.adapters.llm_client.langchain_llm.ChatPromptTemplate.from_template",
        fake_from_template,
    )
    monkeypatch.setattr(
        "llm_chatbot_app.adapters.llm_client.langchain_llm.ChatOpenAI",
        fake_chat_openai,
    )
    monkeypatch.setenv("LITELLM_API_KEY", "test-key")
    monkeypatch.setenv("LITELLM_BASE_URL", "https://litellm.example/v1/")
    gateway = LangChainLLMGateway()

    assert await gateway.complete(
        ChatRequest(prompt="What is hexagonal architecture?", model="gpt-4.1-mini", temperature=0.7)
    ) == "A clear answer"
    assert invocations == [{"question": "What is hexagonal architecture?"}]
