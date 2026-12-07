import base64
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from llm_chatbot_app.adapters.api.http_api import create_app
from llm_chatbot_app.adapters.llm_client import LangChainLLMGateway, OpenAILLMGateway
from llm_chatbot_app.domain.model.chat import (
    ChatRequest,
    ChatResponse,
    ChatStreamChunk,
    LangChainChatRequest,
)
from llm_chatbot_app.domain.model.generated_image import GeneratedImage


class FakeModelCatalog:
    async def list_models(self) -> list[str]:
        return ["gpt-4.1-mini", "gpt-4o-mini"]


class FakeLLMGateway:
    def __init__(self) -> None:
        self.request: ChatRequest | None = None

    async def complete(self, request: ChatRequest) -> ChatResponse:
        self.request = request
        return ChatResponse(text="A text response", output_tokens=23, id="resp-current")


class FakeStreamingLLMGateway(FakeLLMGateway):
    async def stream(self, request: ChatRequest):
        self.request = request
        yield ChatStreamChunk(text="A streamed ")
        yield ChatStreamChunk(text="response")
        yield ChatStreamChunk(output_tokens=7, response_id="resp-stream")


class FakeImageGateway:
    def __init__(self) -> None:
        self.request: dict[str, str] | None = None

    async def generate_image(
        self,
        *,
        prompt: str,
        model: str,
        size: str,
        quality: str,
    ) -> GeneratedImage:
        self.request = {"prompt": prompt, "model": model, "size": size, "quality": quality}
        return GeneratedImage(
            image_bytes=b"\x89PNG\r\n\x1a\nimage-data",
            output_tokens=47,
            id="img-current",
        )


def test_chat_returns_text_and_usage_and_passes_parameters() -> None:
    gateway = FakeLLMGateway()
    client = TestClient(create_app(gateway, gateway, FakeModelCatalog()))

    response = client.post(
        "/chat",
        json={
            "prompt": "What is hexagonal architecture?",
            "model": "test-model",
            "max_completion_tokens": 25,
            "temperature": 0.4,
            "previous_response_id": "resp-previous",
        },
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    assert response.json() == {
        "text": "A text response",
        "output_tokens": 23,
        "id": "resp-current",
    }
    assert gateway.request is not None
    assert gateway.request.prompt == "What is hexagonal architecture?"
    assert gateway.request.model == "test-model"
    assert gateway.request.max_completion_tokens == 25
    assert gateway.request.temperature == 0.4
    assert gateway.request.previous_response_id == "resp-previous"


def test_image_generation_returns_png_and_uses_requested_defaults() -> None:
    image_gateway = FakeImageGateway()
    client = TestClient(
        create_app(
            FakeLLMGateway(),
            FakeLLMGateway(),
            FakeModelCatalog(),
            image_gateway=image_gateway,
        )
    )

    response = client.post("/images/generate", json={"prompt": "A tidy greenhouse"})

    assert response.status_code == 200
    assert response.json() == {
        "id": "img-current",
        "output_tokens": 47,
        "image_base64": base64.b64encode(b"\x89PNG\r\n\x1a\nimage-data").decode("ascii"),
    }
    assert image_gateway.request == {
        "prompt": "A tidy greenhouse",
        "model": "gpt-image-2",
        "size": "1024x1024",
        "quality": "low",
    }


def test_image_generation_validates_size_and_quality() -> None:
    client = TestClient(
        create_app(
            FakeLLMGateway(),
            FakeLLMGateway(),
            FakeModelCatalog(),
            image_gateway=FakeImageGateway(),
        )
    )

    response = client.post(
        "/images/generate",
        json={"prompt": "A tidy greenhouse", "size": "512x512", "quality": "ultra"},
    )

    assert response.status_code == 422


def test_chat_omits_max_completion_tokens_when_not_provided() -> None:
    gateway = FakeLLMGateway()
    client = TestClient(create_app(gateway, gateway, FakeModelCatalog()))

    response = client.post("/chat", json={"prompt": "Hello", "model": "test-model"})

    assert response.status_code == 200
    assert gateway.request == ChatRequest(prompt="Hello", model="test-model")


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
    assert response.headers["content-type"].startswith("text/event-stream")
    assert response.headers["cache-control"] == "no-cache"
    assert 'event: delta\ndata: {"text": "A streamed "}' in response.text
    assert 'event: delta\ndata: {"text": "response"}' in response.text
    assert 'event: usage\ndata: {"output_tokens": 7}' in response.text
    assert 'event: response\ndata: {"id": "resp-stream"}' in response.text
    assert streaming_gateway.request == ChatRequest(
        prompt="Explain streaming",
        model="test-model",
        max_completion_tokens=25,
        temperature=0.4,
    )


def test_chat_stream_omits_max_completion_tokens_when_not_provided() -> None:
    streaming_gateway = FakeStreamingLLMGateway()
    client = TestClient(
        create_app(
            FakeLLMGateway(),
            FakeLLMGateway(),
            FakeModelCatalog(),
            streaming_gateway=streaming_gateway,
        )
    )

    response = client.post("/chat/stream", json={"prompt": "Hello", "model": "test-model"})

    assert response.status_code == 200
    assert streaming_gateway.request == ChatRequest(prompt="Hello", model="test-model")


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
        json={
            "prompt": "What is hexagonal architecture?",
            "model": "gpt-4.1-mini",
            "system": "Follow my system prompt.",
            "human": "What is 2 + 2?",
            "ai": "4",
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "question": "What is hexagonal architecture?",
        "answer": "A text response",
        "output_tokens": 23,
    }
    assert gateway.request is not None
    assert gateway.request.prompt == "What is hexagonal architecture?"
    assert gateway.request.model == "gpt-4.1-mini"
    assert gateway.request.temperature == 0.7
    assert gateway.request == LangChainChatRequest(
        prompt="What is hexagonal architecture?",
        model="gpt-4.1-mini",
        temperature=0.7,
        system="Follow my system prompt.",
        human="What is 2 + 2?",
        ai="4",
    )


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
                usage = type("Usage", (), {"output_tokens": 9})()
                response = type("Response", (), {"usage": usage, "id": "resp-stream"})()
                yield type("Event", (), {"type": "response.completed", "response": response})()

            return events()

    class FakeResponses:
        def stream(self, **kwargs: object) -> FakeResponseStream:
            assert kwargs == {
                "model": "test-model",
                "instructions": "You are a helpful assistant. Please provide a response to the user's prompt.",
                "input": "Hello",
                "max_output_tokens": 42,
                "previous_response_id": "resp-previous",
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
                previous_response_id="resp-previous",
            )
        )
    ]

    assert chunks == [
        ChatStreamChunk(text="Hello "),
        ChatStreamChunk(text="world"),
        ChatStreamChunk(output_tokens=9, response_id="resp-stream"),
    ]


@pytest.mark.asyncio
async def test_openai_gateway_generates_and_decodes_image(monkeypatch: pytest.MonkeyPatch) -> None:
    image_bytes = b"\x89PNG\r\n\x1a\nimage-data"

    class FakeImages:
        async def generate(self, **kwargs: str) -> object:
            assert kwargs == {
                "model": "gpt-image-2",
                "prompt": "A tidy greenhouse",
                "size": "1024x1024",
                "quality": "low",
            }
            image = type(
                "ImageData",
                (),
                {"b64_json": base64.b64encode(image_bytes).decode()},
            )()
            usage = type("Usage", (), {"output_tokens": 53})()
            return type(
                "ImageResponse",
                (),
                {"data": [image], "usage": usage, "id": "img-provider"},
            )()

    class FakeAsyncOpenAI:
        def __init__(self, *, api_key: str, base_url: str) -> None:
            assert api_key == "test-key"
            assert base_url == "https://litellm.example/v1"
            self.images = FakeImages()

        async def __aenter__(self) -> "FakeAsyncOpenAI":
            return self

        async def __aexit__(self, *args: object) -> None:
            return None

    monkeypatch.setattr("llm_chatbot_app.adapters.llm_client.openai_llm.AsyncOpenAI", FakeAsyncOpenAI)
    gateway = OpenAILLMGateway(api_key="test-key", proxy_root="https://litellm.example/v1")

    generated_image = await gateway.generate_image(
        prompt="A tidy greenhouse",
        model="gpt-image-2",
        size="1024x1024",
        quality="low",
    )

    assert generated_image == GeneratedImage(
        image_bytes=image_bytes,
        output_tokens=53,
        id="img-provider",
    )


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
                "previous_response_id": "resp-previous",
            }
            usage = type("Usage", (), {"output_tokens": 11})()
            return type(
                "Response",
                (),
                {"output_text": "A text response", "usage": usage, "id": "resp-current"},
            )()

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

    assert await gateway.complete(
        ChatRequest(
            prompt="Hello",
            model="test-model",
            previous_response_id="resp-previous",
        )
    ) == ChatResponse(text="A text response", output_tokens=11, id="resp-current")


@pytest.mark.asyncio
async def test_langchain_gateway_uses_prompt_and_model_configuration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    invocations: list[dict[str, str]] = []

    class FakeChain:
        async def ainvoke(self, values: dict[str, str]) -> object:
            invocations.append(values)
            return type(
                "Response",
                (),
                {
                    "content": "A clear answer",
                    "usage_metadata": {"output_tokens": 13},
                },
            )()

    class FakePrompt:
        def __or__(self, llm: object) -> FakeChain:
            return FakeChain()

    def fake_from_messages(messages: list[tuple[str, str]]) -> FakePrompt:
        assert messages == [
            ("system", "Follow my system prompt."),
            ("human", "What is 2 + 2?"),
            ("ai", "4"),
            ("human", "Answer this math question: {question}"),
        ]
        return FakePrompt()

    def fake_chat_openai(**kwargs: object) -> object:
        assert kwargs == {
            "model": "gpt-4.1-mini",
            "temperature": 0.7,
            "api_key": "test-key",
            "base_url": "https://litellm.example/v1",
        }
        return object()

    monkeypatch.setattr(
        "llm_chatbot_app.adapters.llm_client.langchain_llm.ChatPromptTemplate.from_messages",
        fake_from_messages,
    )
    monkeypatch.setattr(
        "llm_chatbot_app.adapters.llm_client.langchain_llm.ChatOpenAI",
        fake_chat_openai,
    )
    monkeypatch.setenv("LITELLM_API_KEY", "test-key")
    monkeypatch.setenv("LITELLM_BASE_URL", "https://litellm.example/v1/")
    gateway = LangChainLLMGateway()

    assert await gateway.complete(
        LangChainChatRequest(
            prompt="What is hexagonal architecture?",
            model="gpt-4.1-mini",
            temperature=0.7,
            system="Follow my system prompt.",
            human="What is 2 + 2?",
            ai="4",
        )
    ) == ChatResponse(text="A clear answer", output_tokens=13)
    assert invocations == [{"question": "What is hexagonal architecture?"}]
