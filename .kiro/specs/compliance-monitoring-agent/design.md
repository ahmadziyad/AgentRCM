# Design Document: Regulatory & Compliance Monitoring Agent

## Overview

The Compliance Monitoring Agent is an MVP system built using FastMCP and Strand Agents SDK that implements a multi-source RAG pipeline for monitoring regulatory documents. The system continuously ingests documents from state insurance bulletins, ALTA updates, and internal underwriting manuals, processes them through a vector database, and provides real-time compliance alerts and query capabilities.

The architecture follows a modular design with clear separation between document ingestion, vector storage, RAG retrieval, and alert generation components.

## Architecture

### High-Level Architecture

```mermaid
graph TB
    subgraph "Document Sources"
        A[State Insurance Bulletins]
        B[ALTA Updates]
        C[Internal Underwriting Manuals]
    end
    
    subgraph "Compliance Agent (FastMCP Server)"
        D[Document Ingestion Service]
        E[Vector Store]
        F[RAG Pipeline]
        G[Alert Generator]
        H[MCP Tools Interface]
    end
    
    subgraph "Clients"
        I[Kiro IDE]
        J[CLI Tool]
    end
    
    A --> D
    B --> D
    C --> D
    D --> E
    E --> F
    F --> G
    F --> H
    G --> H
    H --> I
    H --> J
```

### Technology Stack

- **FastMCP**: MCP server framework for exposing agent capabilities
- **Strand Agents SDK**: Agent orchestration and workflow management
- **ChromaDB**: Vector database for document embeddings (lightweight, embeddable)
- **Sentence Transformers**: Embedding model for semantic search
- **Python 3.10+**: Primary implementation language
- **Pydantic**: Data validation and settings management

## Components and Interfaces

### 1. Document Ingestion Service

**Responsibility**: Fetch, parse, and chunk documents from multiple sources

**Key Classes**:
- `DocumentSource` (Abstract Base): Interface for all document sources
- `StateInsuranceBulletinSource`: Fetches state insurance bulletins
- `ALTAUpdateSource`: Fetches ALTA updates
- `UnderwritingManualSource`: Reads internal underwriting manuals
- `DocumentProcessor`: Chunks documents and extracts metadata

**Interface**:
```python
class DocumentSource(ABC):
    @abstractmethod
    async def fetch_documents(self) -> List[Document]
    
    @abstractmethod
    async def check_for_updates(self) -> List[Document]

class Document(BaseModel):
    id: str
    source: str
    title: str
    content: str
    published_date: datetime
    metadata: Dict[str, Any]
```

### 2. Vector Store Manager

**Responsibility**: Manage document embeddings and semantic search

**Key Classes**:
- `VectorStoreManager`: Wrapper around ChromaDB operations
- `EmbeddingService`: Generates embeddings using sentence transformers

**Interface**:
```python
class VectorStoreManager:
    async def add_documents(self, documents: List[Document]) -> None
    
    async def search(self, query: str, top_k: int = 5) -> List[SearchResult]
    
    async def get_document_by_id(self, doc_id: str) -> Optional[Document]

class SearchResult(BaseModel):
    document: Document
    chunk: str
    score: float
    metadata: Dict[str, Any]
```

### 3. RAG Pipeline

**Responsibility**: Retrieve relevant documents and generate contextual responses

**Key Classes**:
- `RAGPipeline`: Orchestrates retrieval and generation
- `ContextBuilder`: Builds context from retrieved documents
- `ResponseGenerator`: Generates responses with citations

**Interface**:
```python
class RAGPipeline:
    async def query(self, question: str, max_sources: int = 5) -> RAGResponse
    
    async def analyze_document(self, document: Document) -> Analysis

class RAGResponse(BaseModel):
    answer: str
    sources: List[SearchResult]
    confidence: float
```

### 4. Alert Generator

**Responsibility**: Detect regulatory changes and generate compliance alerts

**Key Classes**:
- `AlertGenerator`: Analyzes new documents for compliance impacts
- `AlertRule`: Defines conditions for alert generation
- `AlertNotifier`: Delivers alerts through configured channels

**Interface**:
```python
class AlertGenerator:
    async def analyze_new_document(self, document: Document) -> List[ComplianceAlert]
    
    async def check_policy_impact(self, document: Document) -> PolicyImpact

class ComplianceAlert(BaseModel):
    id: str
    severity: str  # "high", "medium", "low"
    title: str
    description: str
    source_document: Document
    relevant_excerpts: List[str]
    impact_areas: List[str]
    created_at: datetime
```

### 5. MCP Tools Interface (FastMCP)

**Responsibility**: Expose agent capabilities as MCP tools

**Exposed Tools**:
- `query_compliance`: Query the RAG pipeline about regulatory topics
- `get_recent_alerts`: Retrieve recent compliance alerts
- `search_documents`: Search for specific regulatory documents
- `analyze_policy`: Analyze a policy against current regulations

**Implementation**:
```python
from fastmcp import FastMCP

mcp = FastMCP("Compliance Monitoring Agent")

@mcp.tool()
async def query_compliance(question: str) -> str:
    """Query the compliance system about regulatory topics"""
    
@mcp.tool()
async def get_recent_alerts(limit: int = 10) -> List[dict]:
    """Get recent compliance alerts"""
    
@mcp.tool()
async def search_documents(query: str, source: Optional[str] = None) -> List[dict]:
    """Search regulatory documents"""
```

### 6. Strand Agent Orchestration

**Responsibility**: Coordinate multi-step compliance workflows

**Key Agents**:
- `MonitoringAgent`: Continuously checks for document updates
- `AnalysisAgent`: Analyzes documents for compliance implications
- `AlertAgent`: Generates and distributes alerts

**Workflow Example**:
```python
from strand import Agent, Workflow

monitoring_workflow = Workflow("compliance_monitoring")

@monitoring_workflow.step()
async def check_sources(context):
    # Check all document sources for updates
    
@monitoring_workflow.step()
async def process_new_documents(context):
    # Process and embed new documents
    
@monitoring_workflow.step()
async def generate_alerts(context):
    # Analyze for compliance impacts and generate alerts
```

## Data Models

### Core Data Models

```python
class Document(BaseModel):
    id: str
    source: str  # "state_bulletin", "alta", "underwriting_manual"
    title: str
    content: str
    published_date: datetime
    url: Optional[str]
    metadata: Dict[str, Any]

class DocumentChunk(BaseModel):
    chunk_id: str
    document_id: str
    content: str
    chunk_index: int
    embedding: Optional[List[float]]

class ComplianceAlert(BaseModel):
    id: str
    severity: str
    title: str
    description: str
    source_document_id: str
    relevant_excerpts: List[str]
    impact_areas: List[str]
    created_at: datetime
    acknowledged: bool = False

class RAGResponse(BaseModel):
    answer: str
    sources: List[SearchResult]
    confidence: float
    generated_at: datetime
```

### Configuration Models

```python
class DocumentSourceConfig(BaseModel):
    source_type: str
    enabled: bool
    check_interval_hours: int
    config: Dict[str, Any]

class AgentConfig(BaseModel):
    embedding_model: str = "all-MiniLM-L6-v2"
    vector_db_path: str = "./data/chroma"
    chunk_size: int = 512
    chunk_overlap: int = 50
    alert_threshold: float = 0.7
    document_sources: List[DocumentSourceConfig]
```

## Error Handling

### Error Categories

1. **Document Source Errors**
   - Network failures when fetching documents
   - Parsing errors for malformed documents
   - Authentication/authorization failures
   - **Strategy**: Retry with exponential backoff, log failures, continue with other sources

2. **Vector Store Errors**
   - Embedding generation failures
   - Database connection issues
   - **Strategy**: Queue failed operations for retry, maintain operation logs

3. **RAG Pipeline Errors**
   - No relevant documents found
   - Low confidence responses
   - **Strategy**: Return explicit "insufficient information" responses with confidence scores

4. **Alert Generation Errors**
   - False positive detection
   - Notification delivery failures
   - **Strategy**: Implement alert validation, queue failed notifications for retry

### Error Response Format

```python
class ErrorResponse(BaseModel):
    error_type: str
    message: str
    details: Optional[Dict[str, Any]]
    timestamp: datetime
    recoverable: bool
```

## Testing Strategy

### Unit Tests

- Test individual components in isolation
- Mock external dependencies (document sources, vector DB)
- Focus on:
  - Document parsing and chunking logic
  - Embedding generation
  - Alert rule evaluation
  - MCP tool interfaces

### Integration Tests

- Test component interactions
- Use test fixtures for sample documents
- Focus on:
  - End-to-end document ingestion pipeline
  - RAG query flow with real embeddings
  - Alert generation from sample regulatory changes

### MVP Testing Approach

For the MVP, we'll use:
- **Sample data**: Pre-loaded set of mock regulatory documents
- **Manual testing**: CLI tool for testing MCP tools
- **Kiro integration**: Test MCP server connection from Kiro IDE
- **Validation**: Verify RAG responses cite correct sources

### Test Data

Create sample documents representing:
- 5 state insurance bulletins (various states, topics)
- 5 ALTA updates (title insurance guidance)
- 3 internal underwriting manual sections

## Implementation Notes

### MVP Scope Limitations

For the MVP, we will:
- Use mock/sample document sources (no real API integrations)
- Implement basic alert rules (keyword-based + semantic similarity)
- Support single-user operation (no authentication)
- Use local file storage for configuration
- Implement CLI-based testing interface

### Future Enhancements (Post-MVP)

- Real API integrations for document sources
- Advanced alert rules with ML-based impact prediction
- Multi-user support with role-based access
- Web dashboard for alert management
- Scheduled monitoring with configurable intervals
- Historical trend analysis
- Integration with ticketing systems
