from typing import Protocol

from llm_chatbot_app.domain.model.generated_image import GeneratedImage


class ImageGateway(Protocol):
    async def generate_image(
        self,
        *,
        prompt: str,
        model: str,
        size: str,
        quality: str,
    ) -> GeneratedImage:
        """Generate an image and return its content and usage metadata."""