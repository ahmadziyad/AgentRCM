"""
Demo script showing how to use the Strand agent workflows.

This script demonstrates:
1. MonitoringAgent - for continuous document monitoring
2. AnalysisAgent - for analyzing documents for compliance implications
"""

import asyncio
import logging
from datetime import datetime

from compliance_agent.agents import MonitoringAgent, AnalysisAgent
from compliance_agent.services.ingestion import IngestionService
from compliance_agent.services.vector_store import VectorStoreManager
from compliance_agent.services.embedding import EmbeddingService
from compliance_agent.services.alert_generator import AlertGenerator
from compliance_agent.services.alert_storage import AlertStore
from compliance_agent.services.rag_pipeline import RAGPipeline
from compliance_agent.services.mock_sources import (
    StateInsuranceBulletinSource,
    ALTAUpdateSource,
    UnderwritingManualSource,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)


async def demo_monitoring_agent():
    """Demonstrate the MonitoringAgent workflow."""
    logger.info("=" * 60)
    logger.info("MONITORING AGENT DEMO")
    logger.info("=" * 60)

    # Initialize services
    embedding_service = EmbeddingService()
    vector_store = VectorStoreManager(
        collection_name="compliance_docs_demo",
        embedding_service=embedding_service,
        persist_directory="./data/chroma_demo",
    )

    # Create document sources
    sources = [
        StateInsuranceBulletinSource(),
        ALTAUpdateSource(),
        UnderwritingManualSource(),
    ]

    # Create ingestion service
    ingestion_service = IngestionService(
        sources=sources,
        vector_store=vector_store,
    )

    # Create alert services
    alert_generator = AlertGenerator(vector_store=vector_store)
    alert_storage = AlertStore(storage_path="./data/alerts_demo.json")

    # Create monitoring agent
    monitoring_agent = MonitoringAgent(
        ingestion_service=ingestion_service,
        alert_generator=alert_generator,
        alert_storage=alert_storage,
        check_interval_seconds=60,  # Check every minute for demo
    )

    # Run a single monitoring cycle
    logger.info("\nRunning single monitoring cycle...")
    results = await monitoring_agent.run_monitoring_cycle()

    logger.info("\nMonitoring Cycle Results:")
    logger.info(f"  Status: {results['status']}")
    logger.info(f"  Check Number: {results['check_number']}")
    logger.info(f"  Duration: {results['duration_seconds']:.2f}s")

    if "workflow_results" in results:
        logger.info("\n  Workflow Steps:")
        for step_name, step_result in results["workflow_results"].items():
            logger.info(f"    {step_name}: {step_result}")

    # Get agent status
    status = monitoring_agent.get_status()
    logger.info("\nMonitoring Agent Status:")
    for key, value in status.items():
        logger.info(f"  {key}: {value}")

    logger.info("\nMonitoring agent demo complete!")


async def demo_analysis_agent():
    """Demonstrate the AnalysisAgent workflow."""
    logger.info("\n" + "=" * 60)
    logger.info("ANALYSIS AGENT DEMO")
    logger.info("=" * 60)

    # Initialize services
    embedding_service = EmbeddingService()
    vector_store = VectorStoreManager(
        collection_name="compliance_docs_demo",
        embedding_service=embedding_service,
        persist_directory="./data/chroma_demo",
    )

    # Create RAG pipeline
    rag_pipeline = RAGPipeline(vector_store=vector_store)

    # Create alert services
    alert_generator = AlertGenerator(vector_store=vector_store)
    alert_storage = AlertStore(storage_path="./data/alerts_demo.json")

    # Create analysis agent
    analysis_agent = AnalysisAgent(
        rag_pipeline=rag_pipeline,
        alert_generator=alert_generator,
        alert_storage=alert_storage,
    )

    # First, ingest some documents so we have data to analyze
    logger.info("\nIngesting sample documents...")
    sources = [
        StateInsuranceBulletinSource(),
        ALTAUpdateSource(),
        UnderwritingManualSource(),
    ]

    ingestion_service = IngestionService(
        sources=sources,
        vector_store=vector_store,
    )

    ingest_results = await ingestion_service.ingest_all_sources()
    logger.info(
        f"Ingested {ingest_results['total_documents']} documents, "
        f"{ingest_results['total_chunks']} chunks"
    )

    # Get a sample document to analyze
    logger.info("\nFetching sample document for analysis...")
    sample_source = StateInsuranceBulletinSource()
    sample_docs = await sample_source.fetch_documents()

    if sample_docs:
        sample_doc = sample_docs[0]
        logger.info(f"\nAnalyzing document: {sample_doc.title}")
        logger.info(f"Source: {sample_doc.source}")
        logger.info(f"Published: {sample_doc.published_date}")

        # Analyze the document
        analysis = await analysis_agent.analyze_document(sample_doc)

        # Display analysis results
        logger.info("\n" + "-" * 60)
        logger.info("ANALYSIS RESULTS")
        logger.info("-" * 60)

        logger.info(f"\nDocument ID: {analysis.document_id}")
        logger.info(f"Confidence Score: {analysis.confidence_score:.2f}")
        logger.info(f"Analyzed At: {analysis.analyzed_at}")

        logger.info(f"\nSummary:\n{analysis.summary}")

        logger.info(f"\nCompliance Implications ({len(analysis.compliance_implications)}):")
        for i, implication in enumerate(analysis.compliance_implications, 1):
            logger.info(f"  {i}. {implication}")

        logger.info(f"\nRelated Documents ({len(analysis.related_documents)}):")
        for i, doc in enumerate(analysis.related_documents[:5], 1):
            logger.info(f"  {i}. {doc['title']}")
            logger.info(f"     Source: {doc['source']}, Relevance: {doc['relevance_score']:.2f}")

        logger.info(f"\nPolicy Impact:")
        logger.info(f"  Severity: {analysis.policy_impact.severity}")
        logger.info(f"  Affected Areas: {', '.join(analysis.policy_impact.affected_areas)}")
        logger.info(f"  Description: {analysis.policy_impact.description}")

        if analysis.policy_impact.recommendations:
            logger.info(f"\n  Recommendations:")
            for i, rec in enumerate(analysis.policy_impact.recommendations, 1):
                logger.info(f"    {i}. {rec}")

        logger.info(f"\nGenerated Alerts ({len(analysis.alerts)}):")
        for i, alert in enumerate(analysis.alerts, 1):
            logger.info(f"  {i}. [{alert.severity.upper()}] {alert.title}")
            logger.info(f"     Impact Areas: {', '.join(alert.impact_areas)}")
            logger.info(f"     Excerpts: {len(alert.relevant_excerpts)}")

        # Get stored alerts
        recent_alerts = await alert_storage.get_recent_alerts(limit=5)
        logger.info(f"\nTotal Stored Alerts: {len(recent_alerts)}")

    else:
        logger.warning("No sample documents available for analysis")

    logger.info("\nAnalysis agent demo complete!")


async def demo_batch_analysis():
    """Demonstrate batch document analysis."""
    logger.info("\n" + "=" * 60)
    logger.info("BATCH ANALYSIS DEMO")
    logger.info("=" * 60)

    # Initialize services
    embedding_service = EmbeddingService()
    vector_store = VectorStoreManager(
        collection_name="compliance_docs_demo",
        embedding_service=embedding_service,
        persist_directory="./data/chroma_demo",
    )

    rag_pipeline = RAGPipeline(vector_store=vector_store)
    alert_generator = AlertGenerator(vector_store=vector_store)
    alert_storage = AlertStore(storage_path="./data/alerts_demo.json")

    analysis_agent = AnalysisAgent(
        rag_pipeline=rag_pipeline,
        alert_generator=alert_generator,
        alert_storage=alert_storage,
    )

    # Get multiple documents
    logger.info("\nFetching documents for batch analysis...")
    sample_source = StateInsuranceBulletinSource()
    documents = await sample_source.fetch_documents()

    if len(documents) >= 2:
        batch_docs = documents[:2]  # Analyze first 2 documents
        logger.info(f"Analyzing {len(batch_docs)} documents in batch...")

        analyses = await analysis_agent.batch_analyze_documents(batch_docs)

        logger.info(f"\nBatch Analysis Complete: {len(analyses)} documents analyzed")

        for i, analysis in enumerate(analyses, 1):
            logger.info(f"\n  Document {i}: {analysis.document_id}")
            logger.info(f"    Confidence: {analysis.confidence_score:.2f}")
            logger.info(f"    Alerts Generated: {len(analysis.alerts)}")
            logger.info(f"    Policy Severity: {analysis.policy_impact.severity}")

    else:
        logger.warning("Not enough documents for batch analysis demo")

    logger.info("\nBatch analysis demo complete!")


async def main():
    """Run all agent demos."""
    try:
        # Demo 1: Monitoring Agent
        await demo_monitoring_agent()

        # Demo 2: Analysis Agent
        await demo_analysis_agent()

        # Demo 3: Batch Analysis
        await demo_batch_analysis()

        logger.info("\n" + "=" * 60)
        logger.info("ALL DEMOS COMPLETE")
        logger.info("=" * 60)

    except Exception as e:
        logger.error(f"Error in demo: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    asyncio.run(main())
