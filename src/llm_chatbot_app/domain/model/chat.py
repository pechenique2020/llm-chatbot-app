from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ChatRequest:
    prompt: str
    model: str = "gpt-6-luna"
    max_completion_tokens: int | None = None
    temperature: float = 1.0
    previous_response_id: str | None = None


@dataclass(frozen=True, slots=True)
class LangChainChatRequest(ChatRequest):
    system: str = "You are a calculator that responds with math."
    human: str = "Answer this math question: What is two plus two?"
    ai: str = "2+2=4"


@dataclass(frozen=True, slots=True)
class ChatResponse:
    text: str
    output_tokens: int | None = None
    id: str | None = None


@dataclass(frozen=True, slots=True)
class ChatStreamChunk:
    text: str = ""
    output_tokens: int | None = None
    response_id: str | None = None
