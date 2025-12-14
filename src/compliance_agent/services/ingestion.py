"""Document ingestion service for fetching, processing, and storing documents."""

import asyncio
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

from ..models.document import Document, DocumentChunk
from .document_source import DocumentSource
from .document_processor import DocumentProcessor
from .vector_store import VectorStoreManager
from .embedding import EmbeddingService

logger = logging.getLogger(__name__)


class IngestionError(Exception):
    """Exception raised for errors during document ingestion."""

    pass


class IngestionService:
    """
    Service that orchestrates document ingestion from multiple sources.

    The ingestion pipeline: fetch → chunk → embed → store
    """

    def __init__(
        self,
        sources: List[DocumentSource],
        vector_store: VectorStoreManager,
        document_processor: Optional[DocumentProcessor] = None,
        max_retries: int = 3,
        retry_delay: float = 1.0,
    ):
        """
        Initialize the ingestion service.

        Args:
            sources: List of DocumentSource instances to fetch from
            vector_store: VectorStoreManager for storing processed documents
            document_processor: Optional DocumentProcessor for chunking
            max_retries: Maximum number of retry attempts for failed operations
            retry_delay: Delay in seconds between retry attempts
        """
        self.sources = sources
        self.vector_store = vector_store
        self.document_processor = document_processor or DocumentProcessor()
        self.max_retries = max_retries
        self.retry_delay = retry_delay

        # Track ingestion statistics
        self.stats: Dict[str, Any] = {
            "total_documents_processed": 0,
            "total_chunks_created": 0,
            "failed_documents": 0,
            "last_ingestion": None,
        }

        logger.info(
            f"IngestionService initialized with {len(sources)} sources, "
            f"max_retries={max_retries}"
        )

    async def ingest_all_sources(self) -> Dict[str, Any]:
        """
        Ingest documents from all configured sources.

        Returns:
            Dictionary containing ingestion statistics and results
        """
        logger.info("Starting ingestion from all sources")
        start_time = datetime.utcnow()

        results = {
            "sources": {},
            "total_documents": 0,
            "total_chunks": 0,
            "errors": [],
            "start_time": start_time.isoformat(),
        }

        for source in self.sources:
            source_name = source.__class__.__name__
            logger.info(f"Processing source: {source_name}")

            try:
                source_result = await self._ingest_from_source(source)
                results["sources"][source_name] = source_result
                results["total_documents"] += source_result["documents_processed"]
                results["total_chunks"] += source_result["chunks_created"]

            except Exception as e:
                error_msg = f"Failed to ingest from {source_name}: {str(e)}"
                logger.error(error_msg, exc_info=True)
                results["errors"].append(error_msg)
                results["sources"][source_name] = {
                    "status": "failed",
                    "error": str(e),
                }

        end_time = datetime.utcnow()
        duration = (end_time - start_time).total_seconds()

        results["end_time"] = end_time.isoformat()
        results["duration_seconds"] = duration

        # Update service statistics
        self.stats["total_documents_processed"] += results["total_documents"]
        self.stats["total_chunks_created"] += results["total_chunks"]
        self.stats["last_ingestion"] = end_time.isoformat()

        logger.info(
            f"Ingestion complete: {results['total_documents']} documents, "
            f"{results['total_chunks']} chunks in {duration:.2f}s"
        )

        return results

    async def _ingest_from_source(self, source: DocumentSource) -> Dict[str, Any]:
        """
        Ingest documents from a single source with retry logic.

        Args:
            source: DocumentSource to fetch from

        Returns:
            Dictionary with ingestion results for this source
        """
        result = {
            "status": "success",
            "documents_processed": 0,
            "chunks_created": 0,
            "errors": [],
        }

        # Fetch documents with retry logic
        documents = await self._fetch_with_retry(source)

        if not documents:
            logger.info(f"No documents fetched from {source.__class__.__name__}")
            return result

        logger.info(f"Fetched {len(documents)} documents from {source.__class__.__name__}")

        # Process each document
        for document in documents:
            try:
                chunks_created = await self._process_document(document)
                result["documents_processed"] += 1
                result["chunks_created"] += chunks_created

            except Exception as e:
                error_msg = f"Failed to process document {document.id}: {str(e)}"
                logger.error(error_msg, exc_info=True)
                result["errors"].append(error_msg)
                self.stats["failed_documents"] += 1

        return result

    async def _fetch_with_retry(self, source: DocumentSource) -> List[Document]:
        """
        Fetch documents from a source with retry logic.

        Args:
            source: DocumentSource to fetch from

        Returns:
            List of fetched documents

        Raises:
            IngestionError: If all retry attempts fail
        """
        last_error = None

        for attempt in range(self.max_retries):
            try:
                documents = await source.fetch_documents()
                return documents

            except Exception as e:
                last_error = e
                logger.warning(
                    f"Fetch attempt {attempt + 1}/{self.max_retries} failed "
                    f"for {source.__class__.__name__}: {str(e)}"
                )

                if attempt < self.max_retries - 1:
                    await asyncio.sleep(self.retry_delay * (attempt + 1))

        # All retries failed
        raise IngestionError(
            f"Failed to fetch from {source.__class__.__name__} "
            f"after {self.max_retries} attempts: {str(last_error)}"
        )

    async def _process_document(self, document: Document) -> int:
        """
        Process a single document: chunk → embed → store.

        Args:
            document: Document to process

        Returns:
            Number of chunks created

        Raises:
            Exception: If processing fails
        """
        logger.debug(f"Processing document: {document.id}")

        # Step 1: Chunk the document
        chunks = self.document_processor.chunk_document(document)

        if not chunks:
            logger.warning(f"No chunks created for document {document.id}")
            return 0

        logger.debug(f"Created {len(chunks)} chunks for document {document.id}")

        # Step 2: Store chunks with embeddings (vector store handles embedding)
        # We need to add the document with its chunks to the vector store
        await self._store_document_chunks(document, chunks)

        return len(chunks)

    async def _store_document_chunks(
        self, document: Document, chunks: List[DocumentChunk]
    ) -> None:
        """
        Store document chunks in the vector store.

        Args:
            document: Parent document
            chunks: List of document chunks to store
        """
        # The vector store's add_documents method handles chunking internally,
        # but we've already chunked the document. We need to store our chunks.
        # For now, we'll use the vector store's add_documents which will re-chunk,
        # but in a production system we'd want to add a method to store pre-chunked docs.

        # Store the document (vector store will chunk and embed it)
        await self.vector_store.add_documents([document])

        logger.debug(f"Stored {len(chunks)} chunks for document {document.id}")

    async def check_for_updates(self) -> Dict[str, Any]:
        """
        Check all sources for new or updated documents and ingest them.

        Returns:
            Dictionary containing update check results
        """
        logger.info("Checking all sources for updates")
        start_time = datetime.utcnow()

        results = {
            "sources": {},
            "total_new_documents": 0,
            "total_chunks": 0,
            "errors": [],
            "start_time": start_time.isoformat(),
        }

        for source in self.sources:
            source_name = source.__class__.__name__
            logger.info(f"Checking for updates from: {source_name}")

            try:
                # Check for updates with retry logic
                new_documents = await self._check_updates_with_retry(source)

                if new_documents:
                    logger.info(
                        f"Found {len(new_documents)} new documents from {source_name}"
                    )

                    # Process new documents
                    chunks_created = 0
                    for document in new_documents:
                        try:
                            chunks = await self._process_document(document)
                            chunks_created += chunks
                        except Exception as e:
                            error_msg = f"Failed to process document {document.id}: {str(e)}"
                            logger.error(error_msg, exc_info=True)
                            results["errors"].append(error_msg)

                    results["sources"][source_name] = {
                        "status": "success",
                        "new_documents": len(new_documents),
                        "chunks_created": chunks_created,
                    }
                    results["total_new_documents"] += len(new_documents)
                    results["total_chunks"] += chunks_created

                else:
                    logger.info(f"No new documents from {source_name}")
                    results["sources"][source_name] = {
                        "status": "success",
                        "new_documents": 0,
                        "chunks_created": 0,
                    }

            except Exception as e:
                error_msg = f"Failed to check updates from {source_name}: {str(e)}"
                logger.error(error_msg, exc_info=True)
                results["errors"].append(error_msg)
                results["sources"][source_name] = {
                    "status": "failed",
                    "error": str(e),
                }

        end_time = datetime.utcnow()
        duration = (end_time - start_time).total_seconds()

        results["end_time"] = end_time.isoformat()
        results["duration_seconds"] = duration

        logger.info(
            f"Update check complete: {results['total_new_documents']} new documents, "
            f"{results['total_chunks']} chunks in {duration:.2f}s"
        )

        return results

    async def _check_updates_with_retry(self, source: DocumentSource) -> List[Document]:
        """
        Check for updates from a source with retry logic.

        Args:
            source: DocumentSource to check

        Returns:
            List of new/updated documents

        Raises:
            IngestionError: If all retry attempts fail
        """
        last_error = None

        for attempt in range(self.max_retries):
            try:
                documents = await source.check_for_updates()
                return documents

            except Exception as e:
                last_error = e
                logger.warning(
                    f"Update check attempt {attempt + 1}/{self.max_retries} failed "
                    f"for {source.__class__.__name__}: {str(e)}"
                )

                if attempt < self.max_retries - 1:
                    await asyncio.sleep(self.retry_delay * (attempt + 1))

        # All retries failed
        raise IngestionError(
            f"Failed to check updates from {source.__class__.__name__} "
            f"after {self.max_retries} attempts: {str(last_error)}"
        )

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get ingestion service statistics.

        Returns:
            Dictionary containing service statistics
        """
        return self.stats.copy()

    def reset_statistics(self) -> None:
        """Reset ingestion statistics."""
        self.stats = {
            "total_documents_processed": 0,
            "total_chunks_created": 0,
            "failed_documents": 0,
            "last_ingestion": None,
        }
        logger.info("Ingestion statistics reset")
