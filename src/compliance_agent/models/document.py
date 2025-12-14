"""Document-related data models."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class Document(BaseModel):
    """Represents a regulatory document from any source."""

    id: str = Field(..., description="Unique identifier for the document")
    source: str = Field(
        ...,
        description="Source type: 'state_bulletin', 'alta', or 'underwriting_manual'",
    )
    title: str = Field(..., description="Document title")
    content: str = Field(..., description="Full document content")
    published_date: datetime = Field(..., description="Date the document was published")
    url: Optional[str] = Field(None, description="URL to the original document")
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata about the document"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "id": "state_bulletin_ca_2024_001",
                "source": "state_bulletin",
                "title": "California Insurance Bulletin 2024-001",
                "content": "This bulletin addresses...",
                "published_date": "2024-01-15T00:00:00Z",
                "url": "https://insurance.ca.gov/bulletins/2024-001",
                "metadata": {"state": "CA", "category": "underwriting"},
            }
        }


class DocumentChunk(BaseModel):
    """Represents a chunk of a document with optional embedding."""

    chunk_id: str = Field(..., description="Unique identifier for the chunk")
    document_id: str = Field(..., description="ID of the parent document")
    content: str = Field(..., description="Text content of the chunk")
    chunk_index: int = Field(..., description="Index of this chunk within the document")
    embedding: Optional[List[float]] = Field(
        None, description="Vector embedding of the chunk content"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata about the chunk"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "chunk_id": "state_bulletin_ca_2024_001_chunk_0",
                "document_id": "state_bulletin_ca_2024_001",
                "content": "This bulletin addresses new underwriting requirements...",
                "chunk_index": 0,
                "embedding": None,
                "metadata": {"token_count": 128},
            }
        }
