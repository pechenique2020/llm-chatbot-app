import base64
import os
from collections.abc import AsyncIterator
from pathlib import Path

from dotenv import load_dotenv
from openai import AsyncOpenAI, OpenAIError

from llm_chatbot_app.domain.model.chat import ChatRequest, ChatResponse, ChatStreamChunk
from llm_chatbot_app.domain.model.generated_image import GeneratedImage


class OpenAILLMGateway:
    def __init__(self, api_key: str | None = None, proxy_root: str | None = None) -> None:
        load_dotenv(dotenv_path=Path.cwd() / ".env")
        self._api_key = api_key or os.getenv("LITELLM_API_KEY")
        configured_proxy_root = proxy_root or os.getenv("LITELLM_BASE_URL")
        self._proxy_root = configured_proxy_root.rstrip("/") if configured_proxy_root else None

    async def complete(self, request: ChatRequest) -> ChatResponse:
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
                    **(
                        {"max_output_tokens": request.max_completion_tokens}
                        if request.max_completion_tokens is not None
                        else {}
                    ),
                    **(
                        {"previous_response_id": request.previous_response_id}
                        if request.previous_response_id is not None
                        else {}
                    ),
                )
        except OpenAIError as error:
            raise RuntimeError("The LLM provider request failed") from error

        content = response.output_text
        if content is None:
            raise RuntimeError("The LLM returned no text content")
        usage = response.usage
        return ChatResponse(
            text=content,
            output_tokens=usage.output_tokens if usage is not None else None,
            id=response.id,
        )

    async def stream(self, request: ChatRequest) -> AsyncIterator[ChatStreamChunk]:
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
                    **(
                        {"max_output_tokens": request.max_completion_tokens}
                        if request.max_completion_tokens is not None
                        else {}
                    ),
                    **(
                        {"previous_response_id": request.previous_response_id}
                        if request.previous_response_id is not None
                        else {}
                    ),
                    temperature=request.temperature,
                ) as stream:
                    async for event in stream:
                        if event.type == "response.output_text.delta":
                            yield ChatStreamChunk(text=event.delta)
                        elif event.type == "response.completed":
                            response = getattr(event, "response", None)
                            usage = getattr(response, "usage", None)
                            yield ChatStreamChunk(
                                output_tokens=usage.output_tokens if usage is not None else None,
                                response_id=getattr(response, "id", None),
                            )
        except OpenAIError as error:
            raise RuntimeError("The LLM provider request failed") from error

    async def generate_image(
        self,
        *,
        prompt: str,
        model: str,
        size: str,
        quality: str,
    ) -> GeneratedImage:
        if not self._api_key:
            raise RuntimeError("LITELLM_API_KEY is not configured")
        if not self._proxy_root:
            raise RuntimeError("LITELLM_BASE_URL is not configured")

        try:
            async with AsyncOpenAI(api_key=self._api_key, base_url=self._proxy_root) as client:
                response = await client.images.generate(
                    model=model,
                    prompt=prompt,
                    size=size,
                    quality=quality,
                )
        except OpenAIError as error:
            raise RuntimeError("The image provider request failed") from error

        if not response.data or not response.data[0].b64_json:
            raise RuntimeError("The image provider returned no image data")

        output_tokens = getattr(response, "output_tokens", None)
        if output_tokens is None:
            output_tokens = getattr(getattr(response, "usage", None), "output_tokens", None)
        
        return GeneratedImage(
            image_bytes=base64.b64decode(response.data[0].b64_json),
            output_tokens=output_tokens,
            id=getattr(response, "id", None),
        )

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
