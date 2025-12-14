"""Mock document source implementations for testing and demonstration."""

import json
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Set

from ..models.document import Document
from .document_source import DocumentSource


class MockDocumentSource(DocumentSource):
    """Base class for mock document sources that load from JSON files."""

    def __init__(self, data_file: str, source_type: str):
        """
        Initialize mock document source.

        Args:
            data_file: Path to JSON file containing sample documents
            source_type: Type identifier for this source
        """
        self.data_file = Path(data_file)
        self.source_type = source_type
        self._fetched_ids: Set[str] = set()
        self._documents: Optional[List[Document]] = None

    def _load_documents(self) -> List[Document]:
        """Load documents from JSON file."""
        if not self.data_file.exists():
            raise FileNotFoundError(f"Sample data file not found: {self.data_file}")

        with open(self.data_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        documents = []
        for item in data:
            # Parse the published_date string to datetime
            published_date = datetime.fromisoformat(
                item['published_date'].replace('Z', '+00:00')
            )

            doc = Document(
                id=item['id'],
                source=self.source_type,
                title=item['title'],
                content=item['content'],
                published_date=published_date,
                url=item.get('url'),
                metadata=item.get('metadata', {}),
            )
            documents.append(doc)

        return documents

    async def fetch_documents(self) -> List[Document]:
        """
        Fetch all available documents from the source.

        Returns:
            List of Document objects from this source.
        """
        if self._documents is None:
            self._documents = self._load_documents()

        # Mark all as fetched
        for doc in self._documents:
            self._fetched_ids.add(doc.id)

        return self._documents

    async def check_for_updates(self) -> List[Document]:
        """
        Check for new or updated documents since last fetch.

        Returns:
            List of new or updated Document objects.
        """
        if self._documents is None:
            self._documents = self._load_documents()

        # Return documents that haven't been fetched yet
        new_documents = [
            doc for doc in self._documents if doc.id not in self._fetched_ids
        ]

        # Mark new documents as fetched
        for doc in new_documents:
            self._fetched_ids.add(doc.id)

        return new_documents


class StateInsuranceBulletinSource(MockDocumentSource):
    """Mock source for state insurance bulletins."""

    def __init__(self, data_file: str = "data/samples/state_bulletins.json"):
        """
        Initialize state insurance bulletin source.

        Args:
            data_file: Path to JSON file containing sample bulletins
        """
        super().__init__(data_file, "state_bulletin")


class ALTAUpdateSource(MockDocumentSource):
    """Mock source for ALTA updates."""

    def __init__(self, data_file: str = "data/samples/alta_updates.json"):
        """
        Initialize ALTA update source.

        Args:
            data_file: Path to JSON file containing sample ALTA updates
        """
        super().__init__(data_file, "alta")


class UnderwritingManualSource(MockDocumentSource):
    """Mock source for internal underwriting manual sections."""

    def __init__(self, data_file: str = "data/samples/underwriting_manual.json"):
        """
        Initialize underwriting manual source.

        Args:
            data_file: Path to JSON file containing sample manual sections
        """
        super().__init__(data_file, "underwriting_manual")
