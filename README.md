# Compliance Monitoring Agent (MVP)

An AI-powered regulatory compliance monitoring system built with FastMCP and Strand Agents SDK. This MVP leverages multi-source RAG (Retrieval-Augmented Generation) pipelines to continuously monitor regulatory sources and provide real-time compliance alerts.

## Overview

The Compliance Monitoring Agent monitors three types of regulatory sources:
- **State Insurance Bulletins**: Official regulatory communications from state insurance departments
- **ALTA Updates**: Updates and guidance from the American Land Title Association
- **Internal Underwriting Manuals**: Internal documentation containing underwriting policies and procedures

The system uses semantic search and RAG to provide contextual compliance information and automatically generates alerts when regulatory changes impact existing policies.

## Features

- **Multi-Source Document Ingestion**: Automatically ingests and processes documents from multiple regulatory sources
- **Semantic Search**: Uses vector embeddings for intelligent document retrieval
- **RAG Pipeline**: Provides contextual answers with source citations
- **Compliance Alerts**: Automatically detects regulatory changes and generates alerts
- **MCP Integration**: Exposes capabilities through FastMCP for integration with Kiro IDE
- **CLI Interface**: Command-line tools for testing and interaction

## MVP Scope

This MVP implementation includes:
- Mock document sources with sample data (no real API integrations)
- Basic alert rules using keyword matching and semantic similarity
- Single-user operation (no authentication)
- Local file storage for configuration and data
- CLI-based testing interface

## Architecture

```
compliance-monitoring-agent/
├── src/
│   └── compliance_agent/
│       ├── models/          # Pydantic data models
│       ├── services/        # Core services (ingestion, RAG, alerts)
│       ├── agents/          # Strand agent implementations
│       └── mcp/             # FastMCP server and tools
├── tests/                   # Test suite
├── data/
│   ├── samples/             # Sample regulatory documents
│   └── chroma/              # Vector database storage
├── config/                  # Configuration files
└── logs/                    # Application logs
```

## Requirements

- Python 3.10 or higher
- pip or uv for package management

## Installation

1. Clone the repository or navigate to the project directory

2. Install dependencies:

```bash
pip install -e .
```

For development with testing tools:

```bash
pip install -e ".[dev]"
```

Alternatively, using `uv`:

```bash
uv pip install -e .
```

## Configuration

The agent configuration is located in `config/agent_config.yaml`. Key settings include:

- **embedding_model**: Sentence transformer model for embeddings (default: "all-MiniLM-L6-v2")
- **vector_db_path**: Path to ChromaDB storage
- **chunk_size**: Document chunk size in tokens (default: 512)
- **chunk_overlap**: Overlap between chunks (default: 50)
- **alert_threshold**: Confidence threshold for generating alerts (default: 0.7)
- **document_sources**: Configuration for each document source

## Usage

### CLI Interface

(To be implemented in later tasks)

```bash
# Initialize the system with sample data
python -m compliance_agent.cli init

# Ingest documents
python -m compliance_agent.cli ingest

# Query the system
python -m compliance_agent.cli query "What are the requirements for title insurance in California?"

# View recent alerts
python -m compliance_agent.cli alerts

# Search documents
python -m compliance_agent.cli search "underwriting guidelines"
```

### MCP Server

The agent is available as an MCP server for integration with Kiro IDE and other MCP-compatible tools.

#### Running the MCP Server

To start the MCP server:

```bash
python -m compliance_agent.mcp.server
```

#### Kiro IDE Integration

1. Add to your Kiro MCP configuration (`.kiro/settings/mcp.json`):

```json
{
  "mcpServers": {
    "compliance-agent": {
      "command": "python",
      "args": ["-m", "compliance_agent.mcp.server"],
      "cwd": "/path/to/compliance-monitoring-agent",
      "disabled": false
    }
  }
}
```

2. Restart Kiro or reconnect the MCP server from the MCP Server view

#### Available MCP Tools

- **query_compliance**: Query the compliance system about regulatory topics
  - Parameters: `question` (str), `max_sources` (int, optional)
  - Returns: Detailed answer with source citations

- **get_recent_alerts**: Retrieve recent compliance alerts
  - Parameters: `limit` (int, optional), `severity` (str, optional)
  - Returns: Formatted list of alerts

- **search_documents**: Search for specific regulatory documents
  - Parameters: `query` (str), `source` (str, optional), `top_k` (int, optional)
  - Returns: List of matching documents with relevance scores

- **analyze_policy**: Analyze policy text against current regulations
  - Parameters: `policy_text` (str), `max_sources` (int, optional)
  - Returns: Analysis report with compliance gaps and recommendations

#### Testing the MCP Server

Run the demo script to test all MCP tools:

```bash
python examples/mcp_server_demo.py
```

For more details, see [MCP Server Documentation](src/compliance_agent/mcp/README.md).

## Development

### Project Structure

- `src/compliance_agent/models/`: Pydantic models for documents, alerts, and responses
- `src/compliance_agent/services/`: Core business logic
  - Document ingestion and processing
  - Vector store management
  - RAG pipeline
  - Alert generation
- `src/compliance_agent/agents/`: Strand agent workflows
- `src/compliance_agent/mcp/`: FastMCP server implementation

### Strand Agent Workflows

The system includes two Strand-based agents for orchestrating compliance workflows:

#### MonitoringAgent

The MonitoringAgent continuously monitors document sources for updates and generates alerts. It orchestrates a three-step workflow:

1. **check_sources**: Checks all configured document sources for new or updated documents
2. **process_new_documents**: Processes and embeds new documents into the vector store
3. **generate_alerts**: Analyzes new documents for compliance impacts and generates alerts

**Usage Example:**

```python
from compliance_agent.agents import MonitoringAgent
from compliance_agent.services.ingestion import IngestionService
from compliance_agent.services.alert_generator import AlertGenerator
from compliance_agent.services.alert_storage import AlertStorage

# Initialize services
monitoring_agent = MonitoringAgent(
    ingestion_service=ingestion_service,
    alert_generator=alert_generator,
    alert_storage=alert_storage,
    check_interval_seconds=3600,  # Check every hour
)

# Run a single monitoring cycle
results = await monitoring_agent.run_monitoring_cycle()

# Or start continuous monitoring
await monitoring_agent.start_continuous_monitoring()
```

#### AnalysisAgent

The AnalysisAgent analyzes documents for compliance implications using the RAG pipeline. It executes a four-step workflow:

1. **extract_information**: Extracts key information and compliance keywords from the document
2. **compare_knowledge_base**: Compares the document against existing knowledge using RAG
3. **analyze_implications**: Identifies compliance implications and assesses policy impact
4. **generate_alerts**: Generates and stores compliance alerts

**Usage Example:**

```python
from compliance_agent.agents import AnalysisAgent
from compliance_agent.services.rag_pipeline import RAGPipeline
from compliance_agent.services.alert_generator import AlertGenerator
from compliance_agent.services.alert_storage import AlertStorage

# Initialize services
analysis_agent = AnalysisAgent(
    rag_pipeline=rag_pipeline,
    alert_generator=alert_generator,
    alert_storage=alert_storage,
)

# Analyze a single document
analysis = await analysis_agent.analyze_document(document)

# Access analysis results
print(f"Confidence: {analysis.confidence_score}")
print(f"Implications: {analysis.compliance_implications}")
print(f"Alerts Generated: {len(analysis.alerts)}")
print(f"Policy Impact Severity: {analysis.policy_impact.severity}")

# Batch analyze multiple documents
analyses = await analysis_agent.batch_analyze_documents(documents)
```

**Demo Script:**

Run the agent workflow demo to see both agents in action:

```bash
python examples/agent_workflow_demo.py
```

This demo shows:
- MonitoringAgent running a monitoring cycle
- AnalysisAgent analyzing individual documents
- Batch document analysis
- Alert generation and storage

### Running Tests

```bash
pytest tests/
```

### Code Formatting

```bash
black src/ tests/
ruff check src/ tests/
```

## Sample Data

The MVP includes sample regulatory documents in `data/samples/`:
- 5 state insurance bulletins
- 5 ALTA updates
- 3 underwriting manual sections

These samples demonstrate the system's capabilities without requiring real API integrations.

## Limitations (MVP)

- Uses mock document sources (no real API integrations)
- Basic alert rules (keyword-based + semantic similarity)
- No authentication or multi-user support
- Local file storage only
- No web dashboard
- Manual monitoring trigger (no scheduled background jobs)

## Future Enhancements

Post-MVP improvements may include:
- Real API integrations for document sources
- Advanced ML-based alert rules
- Multi-user support with role-based access
- Web dashboard for alert management
- Scheduled monitoring with configurable intervals
- Historical trend analysis
- Integration with ticketing systems

## Dependencies

Core dependencies:
- **FastMCP**: MCP server framework
- **Strand Agents SDK**: Agent orchestration
- **ChromaDB**: Vector database
- **sentence-transformers**: Embedding generation
- **Pydantic**: Data validation

See `pyproject.toml` for complete dependency list.

## License

(Add your license information here)

## Support

For issues or questions, please refer to the project documentation or contact the development team.
