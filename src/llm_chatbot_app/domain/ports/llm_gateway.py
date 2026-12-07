from collections.abc import AsyncIterator
from typing import Protocol

from llm_chatbot_app.domain.model.chat import ChatRequest, ChatResponse, ChatStreamChunk


class LLMGateway(Protocol):
    async def complete(self, request: ChatRequest) -> ChatResponse:
        """Generate a text completion and usage for a chat request."""


class StreamingLLMGateway(Protocol):
    def stream(self, request: ChatRequest) -> AsyncIterator[ChatStreamChunk]:
        """Stream text deltas and final usage for a chat request."""
