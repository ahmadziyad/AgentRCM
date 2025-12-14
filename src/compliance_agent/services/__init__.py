"""Services for document ingestion, RAG, and alerts"""

from .embedding import EmbeddingService
from .vector_store import VectorStoreManager
from .document_source import DocumentSource
from .document_processor import DocumentProcessor
from .mock_sources import (
    MockDocumentSource,
    StateInsuranceBulletinSource,
    ALTAUpdateSource,
    UnderwritingManualSource,
)
from .ingestion import IngestionService, IngestionError
from .rag_pipeline import RAGPipeline, ContextBuilder, ResponseGenerator
from .alert_generator import AlertGenerator, AlertRule, PolicyImpact
from .alert_storage import AlertStore
from .alert_notifier import AlertNotifier

__all__ = [
    "EmbeddingService",
    "VectorStoreManager",
    "DocumentSource",
    "DocumentProcessor",
    "MockDocumentSource",
    "StateInsuranceBulletinSource",
    "ALTAUpdateSource",
    "UnderwritingManualSource",
    "IngestionService",
    "IngestionError",
    "RAGPipeline",
    "ContextBuilder",
    "ResponseGenerator",
    "AlertGenerator",
    "AlertRule",
    "PolicyImpact",
    "AlertStore",
    "AlertNotifier",
]
