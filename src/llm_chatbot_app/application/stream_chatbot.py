from collections.abc import AsyncIterator

from llm_chatbot_app.domain.model.chat import ChatRequest, ChatStreamChunk
from llm_chatbot_app.domain.ports.llm_gateway import StreamingLLMGateway


class StreamChatbot:
    def __init__(self, llm_gateway: StreamingLLMGateway) -> None:
        self._llm_gateway = llm_gateway

    async def execute(self, request: ChatRequest) -> AsyncIterator[ChatStreamChunk]:
        async for chunk in self._llm_gateway.stream(request):
            yield chunk
