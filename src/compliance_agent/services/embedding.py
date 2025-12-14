"""Embedding service for generating vector embeddings from text."""

import logging
from typing import List

from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Service for generating embeddings using sentence-transformers."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        """
        Initialize the embedding service.

        Args:
            model_name: Name of the sentence-transformer model to use.
                       Default is "all-MiniLM-L6-v2" which provides a good
                       balance between speed and quality.
        """
        logger.info(f"Initializing EmbeddingService with model: {model_name}")
        self.model_name = model_name
        self.model = SentenceTransformer(model_name)
        logger.info("EmbeddingService initialized successfully")

    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate an embedding vector for a single text chunk.

        Args:
            text: The text to generate an embedding for.

        Returns:
            A list of floats representing the embedding vector.
        """
        if not text or not text.strip():
            logger.warning("Empty text provided for embedding generation")
            return []

        embedding = self.model.encode(text, convert_to_numpy=True)
        return embedding.tolist()

    def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple text chunks efficiently.

        This method is more efficient than calling generate_embedding multiple
        times as it processes texts in batches.

        Args:
            texts: List of text strings to generate embeddings for.

        Returns:
            A list of embedding vectors, one for each input text.
        """
        if not texts:
            logger.warning("Empty text list provided for batch embedding generation")
            return []

        # Filter out empty texts but maintain indices
        valid_texts = []
        valid_indices = []
        for i, text in enumerate(texts):
            if text and text.strip():
                valid_texts.append(text)
                valid_indices.append(i)

        if not valid_texts:
            logger.warning("No valid texts in batch for embedding generation")
            return [[] for _ in texts]

        logger.info(f"Generating embeddings for {len(valid_texts)} texts")
        embeddings = self.model.encode(valid_texts, convert_to_numpy=True, show_progress_bar=False)

        # Reconstruct full list with empty embeddings for invalid texts
        result = [[] for _ in texts]
        for idx, embedding in zip(valid_indices, embeddings):
            result[idx] = embedding.tolist()

        return result

    def get_embedding_dimension(self) -> int:
        """
        Get the dimension of the embedding vectors produced by this model.

        Returns:
            The dimension of the embedding vectors.
        """
        return self.model.get_sentence_embedding_dimension()
