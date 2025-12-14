"""Vector store manager for document embeddings and semantic search."""

import logging
from typing import Dict, List, Optional

import chromadb
from chromadb.config import Settings

from ..models.document import Document, DocumentChunk
from ..models.rag import SearchResult
from .embedding import EmbeddingService

logger = logging.getLogger(__name__)


class VectorStoreManager:
    """Manager for vector store operations using ChromaDB."""

    def __init__(
        self,
        persist_directory: str = "./data/chroma",
        collection_name: str = "compliance_documents",
        embedding_service: Optional[EmbeddingService] = None,
    ):
        """
        Initialize the vector store manager.

        Args:
            persist_directory: Directory path for persistent ChromaDB storage.
            collection_name: Name of the ChromaDB collection to use.
            embedding_service: Optional EmbeddingService instance. If not provided,
                             a new one will be created with default settings.
        """
        logger.info(f"Initializing VectorStoreManager with persist_directory: {persist_directory}")

        # Initialize ChromaDB client with persistent storage
        self.client = chromadb.Client(
            Settings(
                persist_directory=persist_directory,
                anonymized_telemetry=False,
            )
        )

        self.collection_name = collection_name
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"description": "Regulatory compliance documents and chunks"},
        )

        # Initialize embedding service
        self.embedding_service = embedding_service or EmbeddingService()

        # Cache for document metadata
        self._document_cache: Dict[str, Document] = {}

        logger.info(f"VectorStoreManager initialized with collection: {collection_name}")

    async def add_documents(self, documents: List[Document], chunk_size: int = 512) -> None:
        """
        Add documents to the vector store.

        Documents are chunked and embedded before storage. Each chunk is stored
        with its embedding and metadata linking back to the source document.

        Args:
            documents: List of Document objects to add to the vector store.
            chunk_size: Maximum size of each chunk in characters (approximate).
        """
        if not documents:
            logger.warning("No documents provided to add_documents")
            return

        logger.info(f"Adding {len(documents)} documents to vector store")

        all_chunks = []
        all_embeddings = []
        all_ids = []
        all_metadatas = []

        for document in documents:
            # Cache document for later retrieval
            self._document_cache[document.id] = document

            # Chunk the document
            chunks = self._chunk_document(document, chunk_size)

            # Generate embeddings for all chunks
            chunk_texts = [chunk.content for chunk in chunks]
            embeddings = self.embedding_service.generate_embeddings_batch(chunk_texts)

            # Prepare data for ChromaDB
            for chunk, embedding in zip(chunks, embeddings):
                if not embedding:  # Skip empty embeddings
                    continue

                all_chunks.append(chunk.content)
                all_embeddings.append(embedding)
                all_ids.append(chunk.chunk_id)
                all_metadatas.append(
                    {
                        "document_id": chunk.document_id,
                        "chunk_index": chunk.chunk_index,
                        "source": document.source,
                        "title": document.title,
                        "published_date": document.published_date.isoformat(),
                        **chunk.metadata,
                    }
                )

        # Add to ChromaDB collection
        if all_chunks:
            self.collection.add(
                documents=all_chunks,
                embeddings=all_embeddings,
                ids=all_ids,
                metadatas=all_metadatas,
            )
            logger.info(f"Successfully added {len(all_chunks)} chunks to vector store")
        else:
            logger.warning("No valid chunks to add to vector store")

    async def search(self, query: str, top_k: int = 5) -> List[SearchResult]:
        """
        Search for documents using semantic similarity.

        Args:
            query: The search query text.
            top_k: Maximum number of results to return.

        Returns:
            List of SearchResult objects ordered by relevance (highest score first).
        """
        if not query or not query.strip():
            logger.warning("Empty query provided to search")
            return []

        logger.info(f"Searching vector store with query: '{query[:100]}...' (top_k={top_k})")

        # Generate embedding for the query
        query_embedding = self.embedding_service.generate_embedding(query)

        if not query_embedding:
            logger.error("Failed to generate embedding for query")
            return []

        # Query ChromaDB
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )

        # Convert to SearchResult objects
        search_results = []

        if not results["ids"] or not results["ids"][0]:
            logger.info("No results found for query")
            return []

        for i in range(len(results["ids"][0])):
            chunk_id = results["ids"][0][i]
            chunk_text = results["documents"][0][i]
            metadata = results["metadatas"][0][i]
            distance = results["distances"][0][i]

            # Convert distance to similarity score (0-1, higher is better)
            # ChromaDB uses L2 distance, so we convert it to a similarity score
            score = 1.0 / (1.0 + distance)

            # Retrieve the full document
            document_id = metadata.get("document_id")
            document = await self.get_document_by_id(document_id)

            if document:
                search_result = SearchResult(
                    document=document,
                    chunk=chunk_text,
                    score=score,
                    metadata={
                        "chunk_id": chunk_id,
                        "chunk_index": metadata.get("chunk_index", 0),
                        "distance": distance,
                    },
                )
                search_results.append(search_result)

        logger.info(f"Found {len(search_results)} results for query")
        return search_results

    async def get_document_by_id(self, doc_id: str) -> Optional[Document]:
        """
        Retrieve a document by its ID.

        Args:
            doc_id: The unique identifier of the document.

        Returns:
            The Document object if found, None otherwise.
        """
        # Check cache first
        if doc_id in self._document_cache:
            return self._document_cache[doc_id]

        # Query ChromaDB for any chunk from this document
        results = self.collection.get(
            where={"document_id": doc_id},
            limit=1,
            include=["metadatas"],
        )

        if not results["ids"]:
            logger.warning(f"Document not found: {doc_id}")
            return None

        # Reconstruct document from metadata
        metadata = results["metadatas"][0]

        try:
            document = Document(
                id=doc_id,
                source=metadata.get("source", ""),
                title=metadata.get("title", ""),
                content="",  # We don't store full content in chunks
                published_date=metadata.get("published_date", ""),
                url=metadata.get("url"),
                metadata={},
            )
            self._document_cache[doc_id] = document
            return document
        except Exception as e:
            logger.error(f"Error reconstructing document {doc_id}: {e}")
            return None

    def _chunk_document(self, document: Document, chunk_size: int) -> List[DocumentChunk]:
        """
        Split a document into chunks.

        Args:
            document: The document to chunk.
            chunk_size: Maximum size of each chunk in characters.

        Returns:
            List of DocumentChunk objects.
        """
        content = document.content
        chunks = []

        # Simple character-based chunking with overlap
        overlap = chunk_size // 10  # 10% overlap
        start = 0
        chunk_index = 0

        while start < len(content):
            end = start + chunk_size
            chunk_text = content[start:end]

            if chunk_text.strip():  # Only create non-empty chunks
                chunk = DocumentChunk(
                    chunk_id=f"{document.id}_chunk_{chunk_index}",
                    document_id=document.id,
                    content=chunk_text,
                    chunk_index=chunk_index,
                    metadata={
                        "start_pos": start,
                        "end_pos": end,
                    },
                )
                chunks.append(chunk)
                chunk_index += 1

            start = end - overlap

        logger.debug(f"Document {document.id} split into {len(chunks)} chunks")
        return chunks

    def get_collection_stats(self) -> Dict[str, int]:
        """
        Get statistics about the vector store collection.

        Returns:
            Dictionary with collection statistics.
        """
        count = self.collection.count()
        return {
            "total_chunks": count,
            "cached_documents": len(self._document_cache),
        }

    def clear_collection(self) -> None:
        """
        Clear all documents from the collection.

        Warning: This operation cannot be undone.
        """
        logger.warning(f"Clearing collection: {self.collection_name}")
        self.client.delete_collection(self.collection_name)
        self.collection = self.client.create_collection(
            name=self.collection_name,
            metadata={"description": "Regulatory compliance documents and chunks"},
        )
        self._document_cache.clear()
        logger.info("Collection cleared successfully")
