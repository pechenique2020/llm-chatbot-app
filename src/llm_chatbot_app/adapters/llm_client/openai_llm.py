import os
from collections.abc import AsyncIterator
from pathlib import Path

from dotenv import load_dotenv
from openai import AsyncOpenAI, OpenAIError

from llm_chatbot_app.domain.model.chat import ChatRequest


class OpenAILLMGateway:
    def __init__(self, api_key: str | None = None, proxy_root: str | None = None) -> None:
        load_dotenv(dotenv_path=Path.cwd() / ".env")
        self._api_key = api_key or os.getenv("LITELLM_API_KEY")
        configured_proxy_root = proxy_root or os.getenv("LITELLM_BASE_URL")
        self._proxy_root = configured_proxy_root.rstrip("/") if configured_proxy_root else None

    async def complete(self, request: ChatRequest) -> str:
        if not self._api_key:
            raise RuntimeError("LITELLM_API_KEY is not configured")
        if not self._proxy_root:
            raise RuntimeError("LITELLM_BASE_URL is not configured")

        try:
            async with AsyncOpenAI(api_key=self._api_key, base_url=self._proxy_root) as client:
                response = await client.responses.create(
                    model=request.model,
                    instructions="You are a helpful assistant. Please provide a response to the user's prompt.",
                    input=request.prompt,
                )
        except OpenAIError as error:
            raise RuntimeError("The LLM provider request failed") from error

        content = response.output_text
        if content is None:
            raise RuntimeError("The LLM returned no text content")
        return content

    async def stream(self, request: ChatRequest) -> AsyncIterator[str]:
        if not self._api_key:
            raise RuntimeError("LITELLM_API_KEY is not configured")
        if not self._proxy_root:
            raise RuntimeError("LITELLM_BASE_URL is not configured")

        try:
            async with AsyncOpenAI(api_key=self._api_key, base_url=self._proxy_root) as client:
                async with client.responses.stream(
                    model=request.model,
                    instructions="You are a helpful assistant. Please provide a response to the user's prompt.",
                    input=request.prompt,
                    max_output_tokens=request.max_completion_tokens,
                    temperature=request.temperature,
                ) as stream:
                    async for event in stream:
                        if event.type == "response.output_text.delta":
                            yield event.delta
        except OpenAIError as error:
            raise RuntimeError("The LLM provider request failed") from error

    async def list_models(self) -> list[str]:
        if not self._api_key:
            raise RuntimeError("LITELLM_API_KEY is not configured")
        if not self._proxy_root:
            raise RuntimeError("LITELLM_BASE_URL is not configured")

        try:
            async with AsyncOpenAI(api_key=self._api_key, base_url=self._proxy_root) as client:
                models = await client.models.list()
        except OpenAIError as error:
            raise RuntimeError("The LLM provider request failed") from error

        return sorted(model.id for model in models.data)
