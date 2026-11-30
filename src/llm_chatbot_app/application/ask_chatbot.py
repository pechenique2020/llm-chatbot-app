from llm_chatbot_app.domain.model.chat import ChatRequest, ChatResponse
from llm_chatbot_app.domain.ports.llm_gateway import LLMGateway


class AskChatbot:
    def __init__(self, llm_gateway: LLMGateway) -> None:
        self._llm_gateway = llm_gateway

    async def execute(self, request: ChatRequest) -> ChatResponse:
        text = await self._llm_gateway.complete(request)
        return ChatResponse(text=text)
