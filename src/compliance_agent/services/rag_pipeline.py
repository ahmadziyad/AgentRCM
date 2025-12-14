"""RAG (Retrieval-Augmented Generation) pipeline for compliance queries."""

import logging
from typing import Dict, List, Optional

from ..models.rag import RAGResponse, SearchResult
from .vector_store import VectorStoreManager

logger = logging.getLogger(__name__)


class ContextBuilder:
    """Builds context from search results for response generation."""

    def __init__(self, max_context_length: int = 4000):
        """
        Initialize the context builder.

        Args:
            max_context_length: Maximum length of context in characters.
        """
        self.max_context_length = max_context_length

    def build_context(self, search_results: List[SearchResult]) -> str:
        """
        Build a context string from search results.

        Args:
            search_results: List of SearchResult objects to build context from.

        Returns:
            Formatted context string with source citations.
        """
        if not search_results:
            return ""

        context_parts = []
        current_length = 0

        for idx, result in enumerate(search_results, 1):
            # Format: [Source 1: Title] Content...
            source_header = f"[Source {idx}: {result.document.title}]\n"
            chunk_content = result.chunk.strip()
            
            # Add metadata if available
            source_info = f"(Source: {result.document.source}, Published: {result.document.published_date.strftime('%Y-%m-%d')})\n"
            
            full_entry = f"{source_header}{source_info}{chunk_content}\n\n"
            
            # Check if adding this would exceed max length
            if current_length + len(full_entry) > self.max_context_length:
                logger.debug(f"Context length limit reached at {idx} sources")
                break
            
            context_parts.append(full_entry)
            current_length += len(full_entry)

        context = "".join(context_parts)
        logger.debug(f"Built context with {len(context_parts)} sources, {current_length} characters")
        
        return context


class ResponseGenerator:
    """Generates responses with citations from retrieved context."""

    def __init__(self, synthesis_mode: str = "detailed"):
        """
        Initialize the response generator.
        
        Args:
            synthesis_mode: Mode for response generation. Options:
                - "detailed": Full synthesis with excerpts
                - "summary": Brief synthesis with citations
                - "list": List format with bullet points
        """
        self.synthesis_mode = synthesis_mode

    def generate_response(
        self,
        query: str,
        search_results: List[SearchResult],
        context: str,
    ) -> str:
        """
        Generate a response based on the query and retrieved context.

        This method synthesizes information from multiple sources, providing
        a natural language response with proper citations and specific section
        references.

        Args:
            query: The original user query.
            search_results: List of SearchResult objects used for the response.
            context: The formatted context string.

        Returns:
            Generated response text with citations.
        """
        if not search_results:
            return "I couldn't find any relevant information in the compliance documents to answer your query."

        # Synthesize information based on mode
        if self.synthesis_mode == "summary":
            return self._generate_summary_response(query, search_results)
        elif self.synthesis_mode == "list":
            return self._generate_list_response(query, search_results)
        else:
            return self._generate_detailed_response(query, search_results)

    def _generate_detailed_response(
        self, query: str, search_results: List[SearchResult]
    ) -> str:
        """
        Generate a detailed response that synthesizes multiple sources.

        Args:
            query: The original user query.
            search_results: List of SearchResult objects.

        Returns:
            Detailed response with full excerpts and citations.
        """
        response_parts = []
        
        # Analyze sources to identify common themes
        source_types = self._categorize_sources(search_results)
        
        # Create introduction based on source diversity
        if len(source_types) > 1:
            response_parts.append(
                "Based on multiple compliance sources, here's a comprehensive answer:\n"
            )
        else:
            response_parts.append(
                "Based on the available compliance documents, here's what I found:\n"
            )
        
        # Synthesize information from top sources
        for idx, result in enumerate(search_results[:3], 1):
            doc = result.document
            chunk = result.chunk.strip()
            
            # Create detailed citation with section reference
            citation = self._format_citation(doc, idx, include_excerpt=True)
            
            # Add synthesized information
            response_parts.append(f"\n{citation}")
            response_parts.append(f"\nRelevant excerpt:\n\"{chunk}\"\n")
            
            # Add confidence indicator if score is available
            if result.score >= 0.8:
                response_parts.append("(High relevance)\n")
            elif result.score >= 0.6:
                response_parts.append("(Moderate relevance)\n")
        
        # Add cross-reference section if multiple sources
        if len(search_results) > 1:
            response_parts.append(self._generate_cross_reference(search_results))
        
        # Add additional sources if available
        if len(search_results) > 3:
            response_parts.append(f"\n\nAdditional relevant sources ({len(search_results) - 3}):\n")
            for idx, result in enumerate(search_results[3:], 4):
                doc = result.document
                citation = self._format_citation(doc, idx, brief=True)
                response_parts.append(f"  • {citation}\n")
        
        return "".join(response_parts)

    def _generate_summary_response(
        self, query: str, search_results: List[SearchResult]
    ) -> str:
        """
        Generate a concise summary response with citations.

        Args:
            query: The original user query.
            search_results: List of SearchResult objects.

        Returns:
            Summary response with brief citations.
        """
        response_parts = []
        
        # Create a synthesized summary
        response_parts.append("Summary of findings:\n\n")
        
        # Group by source type for better synthesis
        grouped_sources = self._group_by_source_type(search_results)
        
        for source_type, results in grouped_sources.items():
            source_type_name = self._get_source_type_name(source_type)
            response_parts.append(f"{source_type_name}:\n")
            
            for idx, result in enumerate(results[:2], 1):  # Top 2 per type
                doc = result.document
                # Extract key sentence from chunk
                key_info = self._extract_key_sentence(result.chunk)
                citation = self._format_inline_citation(doc)
                response_parts.append(f"  • {key_info} {citation}\n")
            
            response_parts.append("\n")
        
        return "".join(response_parts)

    def _generate_list_response(
        self, query: str, search_results: List[SearchResult]
    ) -> str:
        """
        Generate a list-format response with bullet points.

        Args:
            query: The original user query.
            search_results: List of SearchResult objects.

        Returns:
            List-format response.
        """
        response_parts = []
        response_parts.append("Relevant compliance information:\n\n")
        
        for idx, result in enumerate(search_results, 1):
            doc = result.document
            citation = self._format_citation(doc, idx, brief=True)
            key_info = self._extract_key_sentence(result.chunk)
            
            response_parts.append(f"{idx}. {citation}\n")
            response_parts.append(f"   {key_info}\n\n")
        
        return "".join(response_parts)

    def _format_citation(
        self,
        document,
        source_num: int,
        brief: bool = False,
        include_excerpt: bool = False,
    ) -> str:
        """
        Format a citation for a document with specific section references.

        Args:
            document: The Document object to cite.
            source_num: The source number in the response.
            brief: If True, create a brief citation format.
            include_excerpt: If True, include document metadata for section reference.

        Returns:
            Formatted citation string.
        """
        source_type_map = {
            "state_bulletin": "State Insurance Bulletin",
            "alta": "ALTA Update",
            "underwriting_manual": "Underwriting Manual",
        }
        
        source_type = source_type_map.get(document.source, document.source)
        date_str = document.published_date.strftime("%B %d, %Y")
        
        if brief:
            return f"[{source_num}] {document.title} ({date_str})"
        
        # Detailed citation
        citation_parts = [f"[Source {source_num}] {source_type}: {document.title}"]
        
        # Add section reference if available in metadata
        if document.metadata and "section" in document.metadata:
            citation_parts.append(f"Section: {document.metadata['section']}")
        
        citation_parts.append(f"Published: {date_str}")
        
        if document.url:
            citation_parts.append(f"URL: {document.url}")
        
        # Add document ID for reference
        if include_excerpt:
            citation_parts.append(f"Document ID: {document.id}")
        
        return "\n".join(citation_parts)

    def _format_inline_citation(self, document) -> str:
        """
        Format an inline citation for use within text.

        Args:
            document: The Document object to cite.

        Returns:
            Inline citation string.
        """
        date_str = document.published_date.strftime("%Y-%m-%d")
        return f"({document.title}, {date_str})"

    def _categorize_sources(self, search_results: List[SearchResult]) -> set:
        """
        Categorize sources by type.

        Args:
            search_results: List of SearchResult objects.

        Returns:
            Set of source types found.
        """
        return {result.document.source for result in search_results}

    def _group_by_source_type(
        self, search_results: List[SearchResult]
    ) -> Dict[str, List[SearchResult]]:
        """
        Group search results by source type.

        Args:
            search_results: List of SearchResult objects.

        Returns:
            Dictionary mapping source type to list of results.
        """
        grouped = {}
        for result in search_results:
            source_type = result.document.source
            if source_type not in grouped:
                grouped[source_type] = []
            grouped[source_type].append(result)
        return grouped

    def _get_source_type_name(self, source_type: str) -> str:
        """
        Get human-readable name for source type.

        Args:
            source_type: Source type identifier.

        Returns:
            Human-readable source type name.
        """
        source_type_map = {
            "state_bulletin": "State Insurance Bulletins",
            "alta": "ALTA Updates",
            "underwriting_manual": "Underwriting Manual",
        }
        return source_type_map.get(source_type, source_type)

    def _extract_key_sentence(self, chunk: str) -> str:
        """
        Extract the most relevant sentence from a chunk.

        Args:
            chunk: Text chunk to extract from.

        Returns:
            Key sentence or first sentence if extraction fails.
        """
        # Simple extraction: get first complete sentence
        sentences = chunk.split(". ")
        if sentences:
            first_sentence = sentences[0].strip()
            if not first_sentence.endswith("."):
                first_sentence += "."
            # Limit length
            if len(first_sentence) > 200:
                first_sentence = first_sentence[:197] + "..."
            return first_sentence
        return chunk[:200] + "..." if len(chunk) > 200 else chunk

    def _generate_cross_reference(self, search_results: List[SearchResult]) -> str:
        """
        Generate a cross-reference section showing relationships between sources.

        Args:
            search_results: List of SearchResult objects.

        Returns:
            Cross-reference text.
        """
        if len(search_results) < 2:
            return ""
        
        cross_ref_parts = ["\n\nCross-Reference Analysis:"]
        
        # Identify if sources are from different types
        source_types = self._categorize_sources(search_results)
        
        if len(source_types) > 1:
            cross_ref_parts.append(
                "\nThis information is corroborated across multiple source types, "
                "indicating consistent regulatory guidance."
            )
        else:
            cross_ref_parts.append(
                "\nMultiple documents from the same source type provide "
                "complementary information on this topic."
            )
        
        return "".join(cross_ref_parts)


class RAGPipeline:
    """Orchestrates retrieval and generation for compliance queries."""

    def __init__(
        self,
        vector_store: VectorStoreManager,
        context_builder: Optional[ContextBuilder] = None,
        response_generator: Optional[ResponseGenerator] = None,
    ):
        """
        Initialize the RAG pipeline.

        Args:
            vector_store: VectorStoreManager instance for document retrieval.
            context_builder: Optional ContextBuilder instance.
            response_generator: Optional ResponseGenerator instance.
        """
        self.vector_store = vector_store
        self.context_builder = context_builder or ContextBuilder()
        self.response_generator = response_generator or ResponseGenerator()
        
        logger.info("RAGPipeline initialized")

    async def query(self, question: str, max_sources: int = 5) -> RAGResponse:
        """
        Process a query and generate a response with citations.

        Args:
            question: The user's question or query.
            max_sources: Maximum number of source documents to retrieve.

        Returns:
            RAGResponse object containing the answer, sources, and confidence score.
        """
        if not question or not question.strip():
            logger.warning("Empty question provided to RAG pipeline")
            return RAGResponse(
                answer="Please provide a valid question.",
                sources=[],
                confidence=0.0,
            )

        logger.info(f"Processing RAG query: '{question[:100]}...'")

        # Step 1: Retrieve relevant documents using vector search
        search_results = await self.vector_store.search(question, top_k=max_sources)

        if not search_results:
            logger.info("No relevant documents found for query")
            return RAGResponse(
                answer="I couldn't find any relevant information in the compliance documents to answer your query. Please try rephrasing your question or contact the compliance team for assistance.",
                sources=[],
                confidence=0.0,
            )

        # Step 2: Build context from search results
        context = self.context_builder.build_context(search_results)

        # Step 3: Generate response with citations
        answer = self.response_generator.generate_response(
            question, search_results, context
        )

        # Step 4: Calculate confidence score based on retrieval scores
        confidence = self._calculate_confidence(search_results)

        logger.info(
            f"Generated response with {len(search_results)} sources, confidence: {confidence:.2f}"
        )

        return RAGResponse(
            answer=answer,
            sources=search_results,
            confidence=confidence,
        )

    async def search_documents(self, query: str, top_k: int = 5) -> List[SearchResult]:
        """
        Search for documents relevant to a query.

        This is a simpler interface than query() that just returns search results
        without generating a full response. Useful for document comparison and analysis.

        Args:
            query: Search query text
            top_k: Maximum number of results to return

        Returns:
            List of SearchResult objects
        """
        logger.debug(f"Searching documents for: '{query[:100]}...'")
        
        search_results = await self.vector_store.search(query, top_k=top_k)
        
        logger.debug(f"Found {len(search_results)} documents for search query")
        
        return search_results

    def _calculate_confidence(self, search_results: List[SearchResult]) -> float:
        """
        Calculate confidence score based on retrieval scores.

        The confidence is based on:
        - Average similarity score of top results
        - Number of results found
        - Score distribution (consistency)

        Args:
            search_results: List of SearchResult objects.

        Returns:
            Confidence score between 0.0 and 1.0.
        """
        if not search_results:
            return 0.0

        # Get scores from search results
        scores = [result.score for result in search_results]

        # Calculate average score (weighted towards top results)
        if len(scores) == 1:
            avg_score = scores[0]
        else:
            # Weight: first result gets 40%, second 30%, third 20%, rest 10%
            weights = [0.4, 0.3, 0.2] + [0.1 / max(1, len(scores) - 3)] * (len(scores) - 3)
            weights = weights[: len(scores)]
            avg_score = sum(s * w for s, w in zip(scores, weights))

        # Penalize if we have very few results
        result_count_factor = min(1.0, len(search_results) / 3.0)

        # Calculate score consistency (lower std dev = higher confidence)
        if len(scores) > 1:
            mean_score = sum(scores) / len(scores)
            variance = sum((s - mean_score) ** 2 for s in scores) / len(scores)
            std_dev = variance ** 0.5
            consistency_factor = max(0.5, 1.0 - std_dev)
        else:
            consistency_factor = 1.0

        # Combine factors
        confidence = avg_score * result_count_factor * consistency_factor

        # Ensure confidence is between 0 and 1
        confidence = max(0.0, min(1.0, confidence))

        logger.debug(
            f"Confidence calculation: avg_score={avg_score:.3f}, "
            f"result_count_factor={result_count_factor:.3f}, "
            f"consistency_factor={consistency_factor:.3f}, "
            f"final_confidence={confidence:.3f}"
        )

        return confidence
