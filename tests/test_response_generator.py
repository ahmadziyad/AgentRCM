"""Tests for ResponseGenerator functionality."""

from datetime import datetime

from src.compliance_agent.models.document import Document
from src.compliance_agent.models.rag import SearchResult
from src.compliance_agent.services.rag_pipeline import ResponseGenerator


def test_response_generator_detailed():
    """Test detailed response generation with multiple sources."""
    # Create sample documents
    doc1 = Document(
        id="test_doc_1",
        source="state_bulletin",
        title="California Insurance Bulletin 2024-001",
        content="Full content about underwriting requirements",
        published_date=datetime(2024, 1, 15),
        url="https://example.com/bulletin1",
        metadata={"section": "Section 3.2"},
    )
    
    doc2 = Document(
        id="test_doc_2",
        source="alta",
        title="ALTA Best Practices Update Q1 2024",
        content="Full content about title insurance practices",
        published_date=datetime(2024, 2, 1),
        url="https://example.com/alta1",
        metadata={},
    )
    
    # Create search results
    search_results = [
        SearchResult(
            document=doc1,
            chunk="Commercial properties now require additional flood insurance documentation as per new state regulations.",
            score=0.92,
            metadata={"chunk_index": 0},
        ),
        SearchResult(
            document=doc2,
            chunk="Title insurance policies must include updated disclosure language for commercial transactions.",
            score=0.85,
            metadata={"chunk_index": 1},
        ),
    ]
    
    # Generate response
    generator = ResponseGenerator(synthesis_mode="detailed")
    response = generator.generate_response(
        query="What are the new requirements for commercial properties?",
        search_results=search_results,
        context="",
    )
    
    # Verify response contains key elements
    assert "California Insurance Bulletin 2024-001" in response
    assert "ALTA Best Practices Update Q1 2024" in response
    assert "Commercial properties" in response
    assert "Source 1" in response
    assert "Source 2" in response
    assert "Section 3.2" in response  # Section reference
    assert "January 15, 2024" in response or "2024-01-15" in response
    
    print("✓ Detailed response generation test passed")
    print("\nGenerated Response:")
    print("-" * 80)
    print(response)
    print("-" * 80)


def test_response_generator_summary():
    """Test summary response generation."""
    doc1 = Document(
        id="test_doc_3",
        source="underwriting_manual",
        title="Underwriting Manual Section 5: Risk Assessment",
        content="Full content about risk assessment",
        published_date=datetime(2024, 3, 1),
        metadata={},
    )
    
    search_results = [
        SearchResult(
            document=doc1,
            chunk="Risk assessment must include environmental factors. Properties in flood zones require additional review.",
            score=0.88,
            metadata={},
        ),
    ]
    
    generator = ResponseGenerator(synthesis_mode="summary")
    response = generator.generate_response(
        query="What factors are considered in risk assessment?",
        search_results=search_results,
        context="",
    )
    
    assert "Underwriting Manual" in response
    assert "Risk assessment" in response
    
    print("✓ Summary response generation test passed")
    print("\nGenerated Response:")
    print("-" * 80)
    print(response)
    print("-" * 80)


def test_response_generator_citations():
    """Test citation formatting."""
    doc = Document(
        id="test_doc_4",
        source="state_bulletin",
        title="Texas Insurance Bulletin 2024-005",
        content="Full content",
        published_date=datetime(2024, 4, 10),
        url="https://example.com/tx-bulletin",
        metadata={"section": "Part II.A"},
    )
    
    generator = ResponseGenerator()
    
    # Test detailed citation
    citation = generator._format_citation(doc, 1, include_excerpt=True)
    assert "Source 1" in citation
    assert "State Insurance Bulletin" in citation
    assert "Texas Insurance Bulletin 2024-005" in citation
    assert "April 10, 2024" in citation
    assert "Part II.A" in citation
    assert "test_doc_4" in citation
    
    # Test brief citation
    brief_citation = generator._format_citation(doc, 1, brief=True)
    assert "[1]" in brief_citation
    assert "Texas Insurance Bulletin 2024-005" in brief_citation
    
    # Test inline citation
    inline = generator._format_inline_citation(doc)
    assert "Texas Insurance Bulletin 2024-005" in inline
    assert "2024-04-10" in inline
    
    print("✓ Citation formatting test passed")


def test_response_generator_no_results():
    """Test response when no results are found."""
    generator = ResponseGenerator()
    response = generator.generate_response(
        query="Test query",
        search_results=[],
        context="",
    )
    
    assert "couldn't find" in response.lower()
    
    print("✓ No results test passed")


def test_cross_reference_generation():
    """Test cross-reference analysis for multiple sources."""
    doc1 = Document(
        id="test_doc_5",
        source="state_bulletin",
        title="State Bulletin A",
        content="Content A",
        published_date=datetime(2024, 1, 1),
    )
    
    doc2 = Document(
        id="test_doc_6",
        source="alta",
        title="ALTA Update B",
        content="Content B",
        published_date=datetime(2024, 1, 2),
    )
    
    search_results = [
        SearchResult(document=doc1, chunk="Info from state bulletin", score=0.9, metadata={}),
        SearchResult(document=doc2, chunk="Info from ALTA", score=0.85, metadata={}),
    ]
    
    generator = ResponseGenerator(synthesis_mode="detailed")
    response = generator.generate_response(
        query="Test query",
        search_results=search_results,
        context="",
    )
    
    # Should include cross-reference analysis
    assert "Cross-Reference" in response or "multiple source types" in response
    
    print("✓ Cross-reference generation test passed")


if __name__ == "__main__":
    print("Running ResponseGenerator tests...\n")
    test_response_generator_detailed()
    print()
    test_response_generator_summary()
    print()
    test_response_generator_citations()
    print()
    test_response_generator_no_results()
    print()
    test_cross_reference_generation()
    print("\n✅ All tests passed!")
