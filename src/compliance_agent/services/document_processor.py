"""Document processing utilities for chunking and metadata extraction."""

import re
from typing import Dict, Any, List
from datetime import datetime

from ..models.document import Document, DocumentChunk


class DocumentProcessor:
    """Processes documents by chunking and extracting metadata."""

    def __init__(self, chunk_size: int = 512, chunk_overlap: int = 50):
        """
        Initialize the document processor.

        Args:
            chunk_size: Target size for each chunk in tokens (approximate)
            chunk_overlap: Number of tokens to overlap between chunks
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def _estimate_tokens(self, text: str) -> int:
        """
        Estimate the number of tokens in text.
        Uses a simple heuristic: ~4 characters per token on average.

        Args:
            text: Input text

        Returns:
            Estimated token count
        """
        return len(text) // 4

    def _split_into_sentences(self, text: str) -> List[str]:
        """
        Split text into sentences.

        Args:
            text: Input text

        Returns:
            List of sentences
        """
        # Simple sentence splitting on common punctuation
        sentences = re.split(r'(?<=[.!?])\s+', text)
        return [s.strip() for s in sentences if s.strip()]

    def chunk_document(self, document: Document) -> List[DocumentChunk]:
        """
        Chunk a document into smaller pieces with overlap.

        Args:
            document: Document to chunk

        Returns:
            List of DocumentChunk objects
        """
        sentences = self._split_into_sentences(document.content)
        chunks = []
        current_chunk = []
        current_tokens = 0
        chunk_index = 0

        for sentence in sentences:
            sentence_tokens = self._estimate_tokens(sentence)

            # If adding this sentence would exceed chunk_size, save current chunk
            if current_tokens + sentence_tokens > self.chunk_size and current_chunk:
                chunk_content = ' '.join(current_chunk)
                chunk_id = f"{document.id}_chunk_{chunk_index}"

                # Extract metadata for this chunk
                chunk_metadata = self._extract_chunk_metadata(
                    chunk_content, document, chunk_index
                )

                chunks.append(
                    DocumentChunk(
                        chunk_id=chunk_id,
                        document_id=document.id,
                        content=chunk_content,
                        chunk_index=chunk_index,
                        metadata=chunk_metadata,
                    )
                )

                # Start new chunk with overlap
                # Keep last few sentences for overlap
                overlap_tokens = 0
                overlap_sentences = []
                for s in reversed(current_chunk):
                    s_tokens = self._estimate_tokens(s)
                    if overlap_tokens + s_tokens <= self.chunk_overlap:
                        overlap_sentences.insert(0, s)
                        overlap_tokens += s_tokens
                    else:
                        break

                current_chunk = overlap_sentences
                current_tokens = overlap_tokens
                chunk_index += 1

            current_chunk.append(sentence)
            current_tokens += sentence_tokens

        # Add the last chunk if there's content
        if current_chunk:
            chunk_content = ' '.join(current_chunk)
            chunk_id = f"{document.id}_chunk_{chunk_index}"

            chunk_metadata = self._extract_chunk_metadata(
                chunk_content, document, chunk_index
            )

            chunks.append(
                DocumentChunk(
                    chunk_id=chunk_id,
                    document_id=document.id,
                    content=chunk_content,
                    chunk_index=chunk_index,
                    metadata=chunk_metadata,
                )
            )

        return chunks

    def _extract_chunk_metadata(
        self, chunk_content: str, document: Document, chunk_index: int
    ) -> Dict[str, Any]:
        """
        Extract metadata for a document chunk.

        Args:
            chunk_content: Content of the chunk
            document: Parent document
            chunk_index: Index of this chunk

        Returns:
            Dictionary of metadata
        """
        metadata = {
            "token_count": self._estimate_tokens(chunk_content),
            "char_count": len(chunk_content),
            "source": document.source,
            "document_title": document.title,
            "published_date": document.published_date.isoformat(),
            "chunk_index": chunk_index,
        }

        # Copy relevant document metadata
        if document.url:
            metadata["document_url"] = document.url

        # Add any custom metadata from the document
        if document.metadata:
            for key, value in document.metadata.items():
                if key not in metadata:
                    metadata[key] = value

        return metadata

    def extract_document_metadata(self, document: Document) -> Dict[str, Any]:
        """
        Extract and enrich metadata from a document.

        Args:
            document: Document to extract metadata from

        Returns:
            Dictionary of extracted metadata
        """
        metadata = document.metadata.copy() if document.metadata else {}

        # Add computed metadata
        metadata["content_length"] = len(document.content)
        metadata["estimated_tokens"] = self._estimate_tokens(document.content)
        metadata["processed_at"] = datetime.utcnow().isoformat()

        # Extract keywords (simple approach - most common meaningful words)
        keywords = self._extract_keywords(document.content)
        if keywords:
            metadata["keywords"] = keywords

        return metadata

    def _extract_keywords(self, text: str, top_n: int = 10) -> List[str]:
        """
        Extract top keywords from text using simple frequency analysis.

        Args:
            text: Input text
            top_n: Number of top keywords to return

        Returns:
            List of keywords
        """
        # Simple keyword extraction - remove common stop words
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'be',
            'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will',
            'would', 'should', 'could', 'may', 'might', 'must', 'can', 'this',
            'that', 'these', 'those', 'it', 'its', 'they', 'them', 'their'
        }

        # Extract words
        words = re.findall(r'\b[a-z]{3,}\b', text.lower())

        # Count frequencies
        word_freq = {}
        for word in words:
            if word not in stop_words:
                word_freq[word] = word_freq.get(word, 0) + 1

        # Get top N
        sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        return [word for word, _ in sorted_words[:top_n]]
