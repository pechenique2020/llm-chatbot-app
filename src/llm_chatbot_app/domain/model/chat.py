from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ChatRequest:
    prompt: str
    model: str = "gpt-6-luna"
    max_completion_tokens: int = 500
    temperature: float = 1.0

@dataclass(frozen=True, slots=True)
class ChatResponse:
    text: str
