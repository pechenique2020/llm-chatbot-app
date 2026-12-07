import os
from pathlib import Path
from tempfile import template

from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from openai import OpenAIError

from llm_chatbot_app.domain.model.chat import ChatRequest, ChatResponse, LangChainChatRequest

QUESTION_TEMPLATE = ("human", "Answer this math question: {question}")


class LangChainLLMGateway:
    def __init__(self) -> None:
        load_dotenv(dotenv_path=Path.cwd() / ".env")
        self._api_key = os.getenv("LITELLM_API_KEY")
        self._base_url = os.getenv("LITELLM_BASE_URL")

    async def complete(self, request: ChatRequest) -> ChatResponse:
        if not self._api_key:
            raise RuntimeError("LITELLM_API_KEY is not configured")
        if not self._base_url:
            raise RuntimeError("LITELLM_BASE_URL is not configured")
        

        if not isinstance(request, LangChainChatRequest):
            raise RuntimeError("LangChain prompt parameters are required")

        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", request.system),
                ("human", request.human),
                ("ai", request.ai),
                QUESTION_TEMPLATE,
            ]
        )

        llm = ChatOpenAI(
            model=request.model,
            temperature=request.temperature,
            api_key=self._api_key,
            base_url=self._base_url.rstrip("/"),
        )
        
        try:
            response = await (prompt | llm).ainvoke({"question": request.prompt})
        except OpenAIError as error:
            raise RuntimeError("The LLM provider request failed") from error

        if not isinstance(response.content, str):
            raise RuntimeError("The LLM returned non-text content")
        usage_metadata = response.usage_metadata
        return ChatResponse(
            text=response.content,
            output_tokens=usage_metadata.get("output_tokens") if usage_metadata else None,
        )
