"""RAG pipeline data models."""

from datetime import datetime
from typing import Any, Dict, List

from pydantic import BaseModel, Field

from .document import Document


class SearchResult(BaseModel):
    """Represents a single search result from the vector store."""

    document: Document = Field(..., description="The source document")
    chunk: str = Field(..., description="The relevant text chunk")
    score: float = Field(..., description="Similarity score (0-1)")
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata about the search result"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "document": {
                    "id": "state_bulletin_ca_2024_001",
                    "source": "state_bulletin",
                    "title": "California Insurance Bulletin 2024-001",
                    "content": "Full content...",
                    "published_date": "2024-01-15T00:00:00Z",
                    "url": "https://insurance.ca.gov/bulletins/2024-001",
                    "metadata": {},
                },
                "chunk": "This bulletin addresses new underwriting requirements...",
                "score": 0.92,
                "metadata": {"chunk_index": 0},
            }
        }


class RAGResponse(BaseModel):
    """Represents a response from the RAG pipeline."""

    answer: str = Field(..., description="The generated answer to the query")
    sources: List[SearchResult] = Field(
        default_factory=list, description="Source documents and chunks used to generate the answer"
    )
    confidence: float = Field(
        ..., description="Confidence score for the response (0-1)"
    )
    generated_at: datetime = Field(
        default_factory=datetime.utcnow, description="Timestamp when response was generated"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "answer": "According to California Insurance Bulletin 2024-001, commercial properties now require...",
                "sources": [
                    {
                        "document": {
                            "id": "state_bulletin_ca_2024_001",
                            "source": "state_bulletin",
                            "title": "California Insurance Bulletin 2024-001",
                            "content": "Full content...",
                            "published_date": "2024-01-15T00:00:00Z",
                            "url": "https://insurance.ca.gov/bulletins/2024-001",
                            "metadata": {},
                        },
                        "chunk": "This bulletin addresses new underwriting requirements...",
                        "score": 0.92,
                        "metadata": {},
                    }
                ],
                "confidence": 0.89,
                "generated_at": "2024-01-15T10:30:00Z",
            }
        }
