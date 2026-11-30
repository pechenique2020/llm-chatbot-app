import os
from pathlib import Path
from tempfile import template

from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from openai import OpenAIError

from llm_chatbot_app.domain.model.chat import ChatRequest


class LangChainLLMGateway:
    def __init__(self) -> None:
        load_dotenv(dotenv_path=Path.cwd() / ".env")
        self._api_key = os.getenv("LITELLM_API_KEY")
        self._base_url = os.getenv("LITELLM_BASE_URL")

    async def complete(self, request: ChatRequest) -> str:
        if not self._api_key:
            raise RuntimeError("LITELLM_API_KEY is not configured")
        if not self._base_url:
            raise RuntimeError("LITELLM_BASE_URL is not configured")
        

        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", "You are a calculator that responds with math."),
                ("human", "Answer this math question: What is two plus two?"),
                ("ai", "2+2=4"),
                ("human", "Answer this math question: {question}")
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
        return response.content
