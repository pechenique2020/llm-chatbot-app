from fastapi import FastAPI, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from llm_chatbot_app.application.ask_chatbot import AskChatbot
from llm_chatbot_app.application.list_available_models import ListAvailableModels
from llm_chatbot_app.domain.model.chat import ChatRequest
from llm_chatbot_app.domain.ports.llm_gateway import LLMGateway
from llm_chatbot_app.domain.ports.model_catalog import ModelCatalog


class ChatRequestBody(BaseModel):
    prompt: str = Field(min_length=1)
    model: str = Field(min_length=1)
    max_completion_tokens: int = Field(default=100000, ge=1)
    temperature: float = Field(default=1.0, ge=0.0, le=2.0)


class LangChainQuestionBody(BaseModel):
    prompt: str = Field(min_length=1)
    model: str = Field(min_length=1)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)



def create_app(
    llm_gateway: LLMGateway,
    langchain_gateway: LLMGateway,
    model_catalog: ModelCatalog,
) -> FastAPI:
    app = FastAPI(
        title="LLM Chatbot API",
        description="Hexagonal HTTP API for text completions",
        version="0.1.0",
    )
    ask_chatbot = AskChatbot(llm_gateway)
    ask_langchain = AskChatbot(langchain_gateway)
    list_available_models = ListAvailableModels(model_catalog)

    @app.get("/health", include_in_schema=False)
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/models")
    async def models() -> dict[str, list[str]]:
        try:
            available_models = await list_available_models.execute()
        except RuntimeError as error:
            raise HTTPException(status_code=503, detail=str(error)) from error

        return {"models": available_models}

    @app.post("/chat", response_class=PlainTextResponse)
    async def chat(body: ChatRequestBody) -> PlainTextResponse:
        try:
            response = await ask_chatbot.execute(
                ChatRequest(
                    prompt=body.prompt,
                    model=body.model,
                    max_completion_tokens=body.max_completion_tokens,
                    temperature=body.temperature,
                )
            )
        except RuntimeError as error:
            raise HTTPException(status_code=503, detail=str(error)) from error

        return PlainTextResponse(content=response.text)

    @app.post("/langchain")
    async def ask_with_langchain(body: LangChainQuestionBody) -> dict[str, str]:
        try:
            response = await ask_langchain.execute(
                ChatRequest(
                    prompt=body.prompt,
                    model=body.model,
                    temperature=body.temperature,
                )
            )
        except RuntimeError as error:
            raise HTTPException(status_code=503, detail=str(error)) from error

        return {"question": body.prompt, "answer": response.text}

    return app
