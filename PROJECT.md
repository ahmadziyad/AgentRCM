# Project: Compliance Monitoring Agent

## Mission
To build an AI-powered regulatory compliance monitoring system that leverages multi-source RAG pipelines to continuously monitor regulatory sources, identify changes, and provide real-time compliance alerts to ensure adherence to evolving regulations.

## Current Status: MVP
The project is currently in the **MVP (Minimum Viable Product)** phase.
- **Data Sources**: Uses mock document sources (samples) instead of live API integrations.
- **Alerting**: Basic alert generation based on keyword matching and semantic similarity.
- **User Interface**: Command-line interface (CLI) for testing and interaction.
- **Integration**: Exposed as an MCP (Model Context Protocol) server for IDE integration.

## Architecture Guidelines
The system follows a modular architecture:
- **`src/compliance_agent/`**: The core package.
    - **`agents/`**: Contains Strand-based agent workflows (`MonitoringAgent`, `AnalysisAgent`).
    - **`services/`**: Implements core logic (Ingestion, RAG, Alerts).
    - **`mcp/`**: FastMCP server implementation.
    - **`models/`**: Pydantic data models.
- **`data/`**: Stores sample data and the ChromaDB vector store.

## Technology Stack
- **FastMCP**: For creating the Model Context Protocol server.
- **Strand Agents SDK**: For orchestrating agentic workflows.
- **ChromaDB**: Local vector database for semantic search.
- **Sentence Transformers**: For generating text embeddings.
- **Pydantic**: For robust data validation and modeling.

## Roadmap
### Short-term
- [ ] Refine alert generation logic with more advanced LLM prompts.
- [ ] Add more comprehensive unit and integration tests.
- [ ] Improve CLI usability and output formatting.

### Long-term
- [ ] integrate real regulatory API sources (e.g., State Dept. of Insurance feeds).
- [ ] Implement a web-based dashboard for alert management.
- [ ] Add multi-user support with authentication.
- [ ] Deploy to a cloud environment with scheduled background monitoring.
