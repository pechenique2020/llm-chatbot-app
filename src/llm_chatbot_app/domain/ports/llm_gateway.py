from typing import Protocol

from llm_chatbot_app.domain.model.chat import ChatRequest


class LLMGateway(Protocol):
    async def complete(self, request: ChatRequest) -> str:
        """Generate a text completion for a chat request."""
