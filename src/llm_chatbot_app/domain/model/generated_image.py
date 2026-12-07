from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class GeneratedImage:
    image_bytes: bytes
    output_tokens: int | None = None
    id: str | None = None