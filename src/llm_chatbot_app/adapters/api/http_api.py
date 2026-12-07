import json
import base64
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from llm_chatbot_app.application.ask_chatbot import AskChatbot
from llm_chatbot_app.application.generate_image import GenerateImage
from llm_chatbot_app.application.list_available_models import ListAvailableModels
from llm_chatbot_app.application.stream_chatbot import StreamChatbot
from llm_chatbot_app.domain.model.chat import ChatRequest, ChatStreamChunk, LangChainChatRequest
from llm_chatbot_app.domain.ports.image_gateway import ImageGateway
from llm_chatbot_app.domain.ports.llm_gateway import LLMGateway, StreamingLLMGateway
from llm_chatbot_app.domain.model.model_catalog import ModelCatalog

EXCLUDED_MODEL_IDS = frozenset(
    {"gpt-image-2", "gpt-realtime-1.5", "text-embedding-3-small"}
)


class ChatRequestBody(BaseModel):
    prompt: str = Field(min_length=1)
    model: str = Field(min_length=1)
    max_completion_tokens: int | None = Field(default=None, ge=1)
    temperature: float = Field(default=1.0, ge=0.0, le=2.0)
    previous_response_id: str | None = None


class LangChainQuestionBody(BaseModel):
    prompt: str = Field(min_length=1)
    model: str = Field(min_length=1)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    system: str = "You are a calculator that responds with math."
    human: str = "Answer this math question: What is two plus two?"
    ai: str = "2+2=4"


class ImageGenerationBody(BaseModel):
    prompt: str = Field(min_length=1)
    model: Literal["gpt-image-2"] = "gpt-image-2"
    size: Literal["1024x1024", "1536x1024", "1024x1536"] = "1024x1024"
    quality: Literal["low", "medium", "high", "auto"] = "low"



def create_app(
    llm_gateway: LLMGateway,
    langchain_gateway: LLMGateway,
    model_catalog: ModelCatalog,
    streaming_gateway: StreamingLLMGateway | None = None,
    image_gateway: ImageGateway | None = None,
) -> FastAPI:
    app = FastAPI(
        title="LLM Chatbot API",
        description="Hexagonal HTTP API for text completions",
        version="0.1.0",
    )
    ask_chatbot = AskChatbot(llm_gateway)
    ask_langchain = AskChatbot(langchain_gateway)
    list_available_models = ListAvailableModels(model_catalog)
    stream_chatbot = StreamChatbot(streaming_gateway) if streaming_gateway is not None else None
    generate_image = GenerateImage(image_gateway) if image_gateway is not None else None

    @app.get("/health", include_in_schema=False)
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/models")
    async def models() -> dict[str, list[str]]:
        try:
            available_models = await list_available_models.execute()
        except RuntimeError as error:
            raise HTTPException(status_code=503, detail=str(error)) from error

        available_models = [
            model_id for model_id in available_models if model_id not in EXCLUDED_MODEL_IDS
        ]
        return {"models": available_models}

    @app.post("/images/generate")
    async def generate_image_response(body: ImageGenerationBody) -> dict[str, str | int | None]:
        if generate_image is None:
            raise HTTPException(status_code=503, detail="Image generation is not supported")

        try:
            image = await generate_image.execute(
                prompt=body.prompt,
                model=body.model,
                size=body.size,
                quality=body.quality,
            )
        except RuntimeError as error:
            raise HTTPException(status_code=503, detail=str(error)) from error

        return {
            "id": image.id,
            "output_tokens": image.output_tokens,
            "image_base64": base64.b64encode(image.image_bytes).decode("ascii"),
        }

    @app.post("/chat")
    async def chat(body: ChatRequestBody) -> dict[str, str | int | None]:
        try:
            response = await ask_chatbot.execute(
                ChatRequest(
                    prompt=body.prompt,
                    model=body.model,
                    max_completion_tokens=body.max_completion_tokens,
                    temperature=body.temperature,
                    previous_response_id=body.previous_response_id,
                )
            )
        except RuntimeError as error:
            raise HTTPException(status_code=503, detail=str(error)) from error

        return {
            "text": response.text,
            "output_tokens": response.output_tokens,
            "id": response.id,
        }

    @app.post("/chat/stream")
    async def stream_chat(body: ChatRequestBody) -> StreamingResponse:
        if stream_chatbot is None:
            raise HTTPException(status_code=503, detail="Streaming is not supported by this LLM provider")

        request = ChatRequest(
            prompt=body.prompt,
            model=body.model,
            max_completion_tokens=body.max_completion_tokens,
            temperature=body.temperature,
            previous_response_id=body.previous_response_id,
        )
        chunks = stream_chatbot.execute(request)

        try:
            first_chunk = await anext(chunks)
        except StopAsyncIteration:
            return StreamingResponse(iter(()), media_type="text/event-stream")
        except RuntimeError as error:
            raise HTTPException(status_code=503, detail=str(error)) from error

        def encode_chunk(chunk: ChatStreamChunk) -> list[str]:
            frames = []
            if chunk.text:
                frames.append(f"event: delta\ndata: {json.dumps({'text': chunk.text})}\n\n")
            if chunk.output_tokens is not None:
                frames.append(
                    f"event: usage\ndata: {json.dumps({'output_tokens': chunk.output_tokens})}\n\n"
                )
            if chunk.response_id is not None:
                frames.append(f"event: response\ndata: {json.dumps({'id': chunk.response_id})}\n\n")
            return frames

        async def response_chunks():
            for frame in encode_chunk(first_chunk):
                yield frame
            async for chunk in chunks:
                for frame in encode_chunk(chunk):
                    yield frame

        return StreamingResponse(
            response_chunks(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @app.post("/langchain")
    async def ask_with_langchain(body: LangChainQuestionBody) -> dict[str, str | int | None]:
        try:
            response = await ask_langchain.execute(
                LangChainChatRequest(
                    prompt=body.prompt,
                    model=body.model,
                    temperature=body.temperature,
                    system=body.system,
                    human=body.human,
                    ai=body.ai,
                )
            )
        except RuntimeError as error:
            raise HTTPException(status_code=503, detail=str(error)) from error

        return {
            "question": body.prompt,
            "answer": response.text,
            "output_tokens": response.output_tokens,
        }

    return app
