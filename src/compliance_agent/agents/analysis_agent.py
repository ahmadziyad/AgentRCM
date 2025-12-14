"""Analysis agent for document compliance analysis."""

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from strand import Agent, Workflow, WorkflowContext

from ..models.document import Document
from ..models.alert import ComplianceAlert
from ..services.rag_pipeline import RAGPipeline
from ..services.alert_generator import AlertGenerator, PolicyImpact
from ..services.alert_storage import AlertStore

logger = logging.getLogger(__name__)


class DocumentAnalysis:
    """Structured output from document analysis."""

    def __init__(
        self,
        document_id: str,
        summary: str,
        compliance_implications: List[str],
        related_documents: List[Dict[str, Any]],
        policy_impact: PolicyImpact,
        alerts: List[ComplianceAlert],
        confidence_score: float,
        analyzed_at: datetime,
    ):
        """
        Initialize document analysis results.

        Args:
            document_id: ID of the analyzed document
            summary: Brief summary of the document
            compliance_implications: List of identified compliance implications
            related_documents: List of related documents from knowledge base
            policy_impact: Assessment of policy impact
            alerts: Generated compliance alerts
            confidence_score: Confidence in the analysis (0-1)
            analyzed_at: Timestamp of analysis
        """
        self.document_id = document_id
        self.summary = summary
        self.compliance_implications = compliance_implications
        self.related_documents = related_documents
        self.policy_impact = policy_impact
        self.alerts = alerts
        self.confidence_score = confidence_score
        self.analyzed_at = analyzed_at

    def to_dict(self) -> Dict[str, Any]:
        """Convert analysis to dictionary format."""
        return {
            "document_id": self.document_id,
            "summary": self.summary,
            "compliance_implications": self.compliance_implications,
            "related_documents": self.related_documents,
            "policy_impact": {
                "affected_areas": self.policy_impact.affected_areas,
                "severity": self.policy_impact.severity,
                "description": self.policy_impact.description,
                "recommendations": self.policy_impact.recommendations,
            },
            "alerts": [
                {
                    "id": alert.id,
                    "severity": alert.severity,
                    "title": alert.title,
                    "description": alert.description,
                    "impact_areas": alert.impact_areas,
                }
                for alert in self.alerts
            ],
            "confidence_score": self.confidence_score,
            "analyzed_at": self.analyzed_at.isoformat(),
        }


class AnalysisAgent:
    """
    Agent that analyzes documents for compliance implications.

    This agent uses the RAG pipeline to compare new documents against
    the existing knowledge base and generates structured analysis output.
    """

    def __init__(
        self,
        rag_pipeline: RAGPipeline,
        alert_generator: AlertGenerator,
        alert_storage: AlertStore,
    ):
        """
        Initialize the analysis agent.

        Args:
            rag_pipeline: RAG pipeline for document comparison and analysis
            alert_generator: Service for generating compliance alerts
            alert_storage: Service for storing generated alerts
        """
        self.rag_pipeline = rag_pipeline
        self.alert_generator = alert_generator
        self.alert_storage = alert_storage

        # Create Strand workflow for analysis
        self.workflow = self._create_workflow()

        logger.info("AnalysisAgent initialized")

    def _create_workflow(self) -> Workflow:
        """
        Create the document analysis workflow using Strand SDK.

        Returns:
            Configured Workflow instance
        """
        workflow = Workflow("document_analysis")

        # Step 1: Extract key information from document
        @workflow.step(name="extract_information")
        async def extract_information(context: WorkflowContext) -> Dict[str, Any]:
            """Extract key information and regulatory content from document."""
            logger.info("Workflow step: extract_information")

            document: Document = context.state.get("document")
            if not document:
                return {"status": "error", "error": "No document provided"}

            try:
                # Extract summary (first 500 chars or first few sentences)
                summary = self._extract_summary(document.content)

                # Extract compliance-related keywords and phrases
                compliance_keywords = self._extract_compliance_keywords(document.content)

                context.state["summary"] = summary
                context.state["compliance_keywords"] = compliance_keywords

                logger.info(
                    f"Extracted information from document {document.id}: "
                    f"{len(compliance_keywords)} compliance keywords found"
                )

                return {
                    "status": "success",
                    "summary_length": len(summary),
                    "keywords_found": len(compliance_keywords),
                }

            except Exception as e:
                logger.error(f"Error extracting information: {e}", exc_info=True)
                return {"status": "error", "error": str(e)}

        # Step 2: Compare against existing knowledge base
        @workflow.step(name="compare_knowledge_base", depends_on=["extract_information"])
        async def compare_knowledge_base(context: WorkflowContext) -> Dict[str, Any]:
            """Compare document against existing knowledge base using RAG."""
            logger.info("Workflow step: compare_knowledge_base")

            if context.state.get("error"):
                return {"status": "skipped", "reason": "previous_step_failed"}

            document: Document = context.state.get("document")
            compliance_keywords = context.state.get("compliance_keywords", [])

            try:
                related_documents = []

                # Search for related documents using key phrases
                for keyword in compliance_keywords[:5]:  # Top 5 keywords
                    try:
                        search_results = await self.rag_pipeline.search_documents(
                            query=keyword, top_k=3
                        )

                        for result in search_results:
                            # Exclude the current document
                            if result.document.id != document.id:
                                related_documents.append(
                                    {
                                        "document_id": result.document.id,
                                        "title": result.document.title,
                                        "source": result.document.source,
                                        "relevance_score": result.score,
                                        "excerpt": result.chunk[:200],
                                    }
                                )

                    except Exception as e:
                        logger.warning(f"Error searching for keyword '{keyword}': {e}")
                        continue

                # Deduplicate related documents by ID
                seen_ids = set()
                unique_related = []
                for doc in related_documents:
                    if doc["document_id"] not in seen_ids:
                        seen_ids.add(doc["document_id"])
                        unique_related.append(doc)

                # Sort by relevance and keep top 10
                unique_related.sort(key=lambda x: x["relevance_score"], reverse=True)
                unique_related = unique_related[:10]

                context.state["related_documents"] = unique_related

                logger.info(
                    f"Found {len(unique_related)} related documents in knowledge base"
                )

                return {
                    "status": "success",
                    "related_documents_count": len(unique_related),
                }

            except Exception as e:
                logger.error(f"Error comparing knowledge base: {e}", exc_info=True)
                return {"status": "error", "error": str(e)}

        # Step 3: Analyze compliance implications
        @workflow.step(name="analyze_implications", depends_on=["compare_knowledge_base"])
        async def analyze_implications(context: WorkflowContext) -> Dict[str, Any]:
            """Analyze compliance implications of the document."""
            logger.info("Workflow step: analyze_implications")

            if context.state.get("error"):
                return {"status": "skipped", "reason": "previous_step_failed"}

            document: Document = context.state.get("document")
            related_documents = context.state.get("related_documents", [])

            try:
                # Identify compliance implications
                implications = self._identify_implications(
                    document, related_documents
                )

                # Assess policy impact
                policy_impact = await self.alert_generator.check_policy_impact(document)

                context.state["compliance_implications"] = implications
                context.state["policy_impact"] = policy_impact

                logger.info(
                    f"Identified {len(implications)} compliance implications, "
                    f"severity: {policy_impact.severity}"
                )

                return {
                    "status": "success",
                    "implications_count": len(implications),
                    "policy_severity": policy_impact.severity,
                }

            except Exception as e:
                logger.error(f"Error analyzing implications: {e}", exc_info=True)
                return {"status": "error", "error": str(e)}

        # Step 4: Generate alerts
        @workflow.step(name="generate_alerts", depends_on=["analyze_implications"])
        async def generate_alerts(context: WorkflowContext) -> Dict[str, Any]:
            """Generate compliance alerts based on analysis."""
            logger.info("Workflow step: generate_alerts")

            if context.state.get("error"):
                return {"status": "skipped", "reason": "previous_step_failed"}

            document: Document = context.state.get("document")

            try:
                # Generate alerts using alert generator
                alerts = await self.alert_generator.analyze_new_document(document)

                # Store alerts
                for alert in alerts:
                    await self.alert_storage.store_alert(alert)

                context.state["alerts"] = alerts

                logger.info(f"Generated and stored {len(alerts)} alerts")

                return {
                    "status": "success",
                    "alerts_generated": len(alerts),
                }

            except Exception as e:
                logger.error(f"Error generating alerts: {e}", exc_info=True)
                return {"status": "error", "error": str(e)}

        return workflow

    async def analyze_document(self, document: Document) -> DocumentAnalysis:
        """
        Analyze a document for compliance implications.

        Args:
            document: Document to analyze

        Returns:
            DocumentAnalysis object with structured analysis results
        """
        logger.info(f"Starting analysis of document: {document.id}")
        start_time = datetime.utcnow()

        # Initialize workflow context with document
        context = WorkflowContext()
        context.state["document"] = document

        try:
            # Execute the analysis workflow
            workflow_results = await self.workflow.execute(context)

            # Extract results from context
            summary = context.state.get("summary", "")
            compliance_implications = context.state.get("compliance_implications", [])
            related_documents = context.state.get("related_documents", [])
            policy_impact = context.state.get("policy_impact")
            alerts = context.state.get("alerts", [])

            # Calculate confidence score based on workflow success
            confidence_score = self._calculate_confidence(workflow_results, context)

            analysis = DocumentAnalysis(
                document_id=document.id,
                summary=summary,
                compliance_implications=compliance_implications,
                related_documents=related_documents,
                policy_impact=policy_impact,
                alerts=alerts,
                confidence_score=confidence_score,
                analyzed_at=datetime.utcnow(),
            )

            duration = (datetime.utcnow() - start_time).total_seconds()
            logger.info(
                f"Document analysis completed in {duration:.2f}s: "
                f"{len(alerts)} alerts, confidence={confidence_score:.2f}"
            )

            return analysis

        except Exception as e:
            logger.error(f"Error in document analysis: {e}", exc_info=True)
            raise

    def _extract_summary(self, content: str, max_length: int = 500) -> str:
        """
        Extract a summary from document content.

        Args:
            content: Document content
            max_length: Maximum summary length

        Returns:
            Summary text
        """
        # Simple extraction: first max_length characters
        if len(content) <= max_length:
            return content.strip()

        # Try to break at sentence boundary
        summary = content[:max_length]
        last_period = summary.rfind(".")

        if last_period > max_length * 0.7:  # If we found a period in last 30%
            summary = summary[: last_period + 1]
        else:
            summary = summary + "..."

        return summary.strip()

    def _extract_compliance_keywords(self, content: str) -> List[str]:
        """
        Extract compliance-related keywords and phrases from content.

        Args:
            content: Document content

        Returns:
            List of compliance keywords
        """
        import re

        # Regulatory keywords to look for
        regulatory_patterns = [
            r"\b(shall|must|required|mandatory|prohibited)\s+\w+(?:\s+\w+){0,5}",
            r"\b(effective\s+(?:immediately|date|on))\b",
            r"\b(compliance|regulation|regulatory|policy)\s+\w+(?:\s+\w+){0,3}",
            r"\b(underwriting|endorsement|coverage|premium|rate)\s+\w+(?:\s+\w+){0,3}",
        ]

        keywords = []
        content_lower = content.lower()

        for pattern in regulatory_patterns:
            matches = re.finditer(pattern, content_lower, re.IGNORECASE)
            for match in matches:
                keyword = match.group(0).strip()
                if len(keyword) > 10 and keyword not in keywords:  # Avoid duplicates
                    keywords.append(keyword)

        return keywords[:20]  # Return top 20 keywords

    def _identify_implications(
        self, document: Document, related_documents: List[Dict[str, Any]]
    ) -> List[str]:
        """
        Identify compliance implications based on document and related documents.

        Args:
            document: Document being analyzed
            related_documents: Related documents from knowledge base

        Returns:
            List of compliance implications
        """
        implications = []

        # Check for updates to existing regulations
        if related_documents:
            implications.append(
                f"This document may update or supersede {len(related_documents)} "
                f"existing regulation(s) in the knowledge base"
            )

        # Check for new requirements
        content_lower = document.content.lower()
        if any(
            keyword in content_lower
            for keyword in ["new requirement", "must now", "shall require"]
        ):
            implications.append(
                "Document introduces new requirements that may affect current practices"
            )

        # Check for prohibitions
        if any(
            keyword in content_lower
            for keyword in ["prohibited", "shall not", "may not", "forbidden"]
        ):
            implications.append(
                "Document contains prohibitions or restrictions on certain practices"
            )

        # Check for deadlines
        if any(
            keyword in content_lower
            for keyword in [
                "effective immediately",
                "deadline",
                "by date",
                "no later than",
            ]
        ):
            implications.append(
                "Document includes time-sensitive requirements or deadlines"
            )

        # Check for form/documentation changes
        if any(
            keyword in content_lower
            for keyword in ["form", "endorsement", "documentation", "disclosure"]
        ):
            implications.append(
                "Document may require updates to forms or documentation"
            )

        # If no specific implications found, add general one
        if not implications:
            implications.append(
                "Document contains regulatory information that should be reviewed for compliance"
            )

        return implications

    def _calculate_confidence(
        self, workflow_results: Dict[str, Any], context: WorkflowContext
    ) -> float:
        """
        Calculate confidence score for the analysis.

        Args:
            workflow_results: Results from workflow execution
            context: Workflow context with state

        Returns:
            Confidence score between 0 and 1
        """
        confidence = 1.0

        # Reduce confidence if any step failed
        for step_name, step_result in workflow_results.items():
            if isinstance(step_result, dict):
                if step_result.get("status") == "error":
                    confidence *= 0.5
                elif step_result.get("status") == "skipped":
                    confidence *= 0.7

        # Adjust based on related documents found
        related_docs = context.state.get("related_documents", [])
        if len(related_docs) == 0:
            confidence *= 0.8  # Lower confidence if no related docs
        elif len(related_docs) >= 5:
            confidence *= 1.0  # High confidence with many related docs

        # Adjust based on compliance keywords found
        keywords = context.state.get("compliance_keywords", [])
        if len(keywords) < 3:
            confidence *= 0.9  # Lower confidence with few keywords

        return max(0.0, min(1.0, confidence))  # Clamp between 0 and 1

    async def batch_analyze_documents(
        self, documents: List[Document]
    ) -> List[DocumentAnalysis]:
        """
        Analyze multiple documents in batch.

        Args:
            documents: List of documents to analyze

        Returns:
            List of DocumentAnalysis results
        """
        logger.info(f"Starting batch analysis of {len(documents)} documents")

        analyses = []
        for i, document in enumerate(documents, 1):
            try:
                logger.info(f"Analyzing document {i}/{len(documents)}: {document.id}")
                analysis = await self.analyze_document(document)
                analyses.append(analysis)

            except Exception as e:
                logger.error(
                    f"Error analyzing document {document.id}: {e}", exc_info=True
                )
                # Continue with next document
                continue

        logger.info(
            f"Batch analysis complete: {len(analyses)}/{len(documents)} successful"
        )

        return analyses
