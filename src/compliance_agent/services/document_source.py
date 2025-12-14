"""Abstract base class and implementations for document sources."""

from abc import ABC, abstractmethod
from typing import List

from ..models.document import Document


class DocumentSource(ABC):
    """Abstract base class for all document sources."""

    @abstractmethod
    async def fetch_documents(self) -> List[Document]:
        """
        Fetch all available documents from the source.

        Returns:
            List of Document objects from this source.
        """
        pass

    @abstractmethod
    async def check_for_updates(self) -> List[Document]:
        """
        Check for new or updated documents since last fetch.

        Returns:
            List of new or updated Document objects.
        """
        pass
