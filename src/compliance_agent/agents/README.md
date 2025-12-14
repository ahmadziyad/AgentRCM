# Strand Agent Workflows

This directory contains Strand-based agent implementations for the Compliance Monitoring Agent.

## Agents

### MonitoringAgent (`monitoring_agent.py`)

The MonitoringAgent orchestrates continuous monitoring of document sources for regulatory updates.

**Workflow Steps:**
1. `check_sources` - Checks all document sources for new/updated documents
2. `process_new_documents` - Processes and embeds new documents (checkpoint step)
3. `generate_alerts` - Generates compliance alerts for new documents

**Key Features:**
- Periodic monitoring with configurable intervals
- Workflow state management and error recovery
- Statistics tracking (check count, error count, last check time)
- Support for both single-cycle and continuous monitoring modes

**Methods:**
- `run_monitoring_cycle()` - Execute a single monitoring cycle
- `start_continuous_monitoring()` - Start continuous monitoring loop
- `stop_monitoring()` - Stop continuous monitoring
- `get_status()` - Get current agent status
- `run_immediate_check()` - Run immediate check without waiting

### AnalysisAgent (`analysis_agent.py`)

The AnalysisAgent analyzes documents for compliance implications using RAG-based comparison against the knowledge base.

**Workflow Steps:**
1. `extract_information` - Extract summary and compliance keywords
2. `compare_knowledge_base` - Search for related documents using RAG
3. `analyze_implications` - Identify compliance implications and policy impact
4. `generate_alerts` - Generate and store compliance alerts

**Key Features:**
- Structured analysis output with confidence scoring
- RAG-based document comparison
- Policy impact assessment
- Batch document analysis support

**Methods:**
- `analyze_document(document)` - Analyze a single document
- `batch_analyze_documents(documents)` - Analyze multiple documents

**Output:**
Returns `DocumentAnalysis` object containing:
- Summary of the document
- Compliance implications
- Related documents from knowledge base
- Policy impact assessment
- Generated alerts
- Confidence score

## Usage

See `examples/agent_workflow_demo.py` for complete usage examples.

### MonitoringAgent Example

```python
from compliance_agent.agents import MonitoringAgent

monitoring_agent = MonitoringAgent(
    ingestion_service=ingestion_service,
    alert_generator=alert_generator,
    alert_storage=alert_storage,
    check_interval_seconds=3600,
)

# Single cycle
results = await monitoring_agent.run_monitoring_cycle()

# Continuous monitoring
await monitoring_agent.start_continuous_monitoring()
```

### AnalysisAgent Example

```python
from compliance_agent.agents import AnalysisAgent

analysis_agent = AnalysisAgent(
    rag_pipeline=rag_pipeline,
    alert_generator=alert_generator,
    alert_storage=alert_storage,
)

# Analyze document
analysis = await analysis_agent.analyze_document(document)

print(f"Confidence: {analysis.confidence_score}")
print(f"Alerts: {len(analysis.alerts)}")
print(f"Severity: {analysis.policy_impact.severity}")
```

## Workflow State Management

Both agents use Strand's `WorkflowContext` for state management:

- State is passed between workflow steps
- Errors in one step can be detected by subsequent steps
- Each step returns a status dictionary with results
- Failed steps set error state to skip dependent steps

## Error Handling

- Each workflow step has try-except error handling
- Errors are logged and returned in step results
- Dependent steps check for errors and skip if needed
- MonitoringAgent tracks error count across cycles

## Integration with Services

The agents integrate with existing services:

- **IngestionService**: Document fetching and processing
- **AlertGenerator**: Alert rule evaluation and generation
- **AlertStorage**: Persistent alert storage
- **RAGPipeline**: Document search and comparison
- **VectorStoreManager**: Semantic search capabilities

## Requirements

Implements requirements from the design document:
- Requirement 4.2: Use Strand Agents SDK for agent orchestration
- Workflow-based document monitoring
- Structured document analysis
- Error recovery and state management
