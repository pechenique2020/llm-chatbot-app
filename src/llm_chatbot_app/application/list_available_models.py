from llm_chatbot_app.domain.ports.model_catalog import ModelCatalog


class ListAvailableModels:
    def __init__(self, model_catalog: ModelCatalog) -> None:
        self._model_catalog = model_catalog

    async def execute(self) -> list[str]:
        return await self._model_catalog.list_models()
