from typing import Protocol


class ModelCatalog(Protocol):
    async def list_models(self) -> list[str]:
        """Return the available model identifiers."""
