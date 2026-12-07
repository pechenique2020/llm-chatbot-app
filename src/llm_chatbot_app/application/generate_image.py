from llm_chatbot_app.domain.model.generated_image import GeneratedImage
from llm_chatbot_app.domain.ports.image_gateway import ImageGateway


class GenerateImage:
    def __init__(self, image_gateway: ImageGateway) -> None:
        self._image_gateway = image_gateway

    async def execute(
        self,
        *,
        prompt: str,
        model: str,
        size: str,
        quality: str,
    ) -> GeneratedImage:
        return await self._image_gateway.generate_image(
            prompt=prompt,
            model=model,
            size=size,
            quality=quality,
        )