from collections.abc import AsyncIterator
from typing import Protocol

from llm_chatbot_app.domain.model.chat import ChatRequest


class LLMGateway(Protocol):
    async def complete(self, request: ChatRequest) -> str:
        """Generate a text completion for a chat request."""


class StreamingLLMGateway(Protocol):
    def stream(self, request: ChatRequest) -> AsyncIterator[str]:
        """Stream text deltas for a chat request."""
