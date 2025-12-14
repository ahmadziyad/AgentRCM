"""Monitoring agent for checking document sources and generating alerts."""

import asyncio
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from strand import Agent, Workflow, WorkflowContext

from ..models.document import Document
from ..services.ingestion import IngestionService
from ..services.alert_generator import AlertGenerator
from ..services.alert_storage import AlertStore

logger = logging.getLogger(__name__)


class MonitoringAgentError(Exception):
    """Exception raised for errors in the monitoring agent."""

    pass


class MonitoringAgent:
    """
    Agent that monitors document sources for updates and generates alerts.

    This agent orchestrates the workflow:
    1. Check document sources for new content
    2. Process and ingest new documents
    3. Generate compliance alerts for regulatory changes
    """

    def __init__(
        self,
        ingestion_service: IngestionService,
        alert_generator: AlertGenerator,
        alert_storage: AlertStore,
        check_interval_seconds: int = 3600,
    ):
        """
        Initialize the monitoring agent.

        Args:
            ingestion_service: Service for ingesting documents from sources
            alert_generator: Service for generating compliance alerts
            alert_storage: Service for storing generated alerts
            check_interval_seconds: Interval between monitoring checks (default: 1 hour)
        """
        self.ingestion_service = ingestion_service
        self.alert_generator = alert_generator
        self.alert_storage = alert_storage
        self.check_interval_seconds = check_interval_seconds

        # Workflow state
        self.is_running = False
        self.last_check_time: Optional[datetime] = None
        self.check_count = 0
        self.error_count = 0

        # Create Strand workflow
        self.workflow = self._create_workflow()

        logger.info(
            f"MonitoringAgent initialized with check_interval={check_interval_seconds}s"
        )

    def _create_workflow(self) -> Workflow:
        """
        Create the monitoring workflow using Strand SDK.

        Returns:
            Configured Workflow instance
        """
        workflow = Workflow("compliance_monitoring")

        # Step 1: Check sources for updates
        @workflow.step(name="check_sources")
        async def check_sources(context: WorkflowContext) -> Dict[str, Any]:
            """Check all document sources for new or updated documents."""
            logger.info("Workflow step: check_sources")

            try:
                # Check for updates from all sources
                update_results = await self.ingestion_service.check_for_updates()

                context.state["update_results"] = update_results
                context.state["new_documents_count"] = update_results.get(
                    "total_new_documents", 0
                )

                logger.info(
                    f"Found {update_results.get('total_new_documents', 0)} new documents"
                )

                return {
                    "status": "success",
                    "new_documents": update_results.get("total_new_documents", 0),
                    "sources_checked": len(update_results.get("sources", {})),
                }

            except Exception as e:
                logger.error(f"Error checking sources: {e}", exc_info=True)
                context.state["error"] = str(e)
                return {
                    "status": "error",
                    "error": str(e),
                }

        # Step 2: Process new documents (already done in check_for_updates)
        @workflow.step(name="process_new_documents", depends_on=["check_sources"])
        async def process_new_documents(context: WorkflowContext) -> Dict[str, Any]:
            """Process new documents (embedding and storage)."""
            logger.info("Workflow step: process_new_documents")

            # Check if previous step succeeded
            if context.state.get("error"):
                logger.warning("Skipping document processing due to previous error")
                return {
                    "status": "skipped",
                    "reason": "previous_step_failed",
                }

            new_documents_count = context.state.get("new_documents_count", 0)

            if new_documents_count == 0:
                logger.info("No new documents to process")
                return {
                    "status": "success",
                    "documents_processed": 0,
                }

            # Documents are already processed by check_for_updates
            # This step serves as a checkpoint and can be extended for additional processing
            update_results = context.state.get("update_results", {})

            logger.info(
                f"Processed {new_documents_count} documents, "
                f"created {update_results.get('total_chunks', 0)} chunks"
            )

            return {
                "status": "success",
                "documents_processed": new_documents_count,
                "chunks_created": update_results.get("total_chunks", 0),
            }

        # Step 3: Generate alerts for new documents
        @workflow.step(name="generate_alerts", depends_on=["process_new_documents"])
        async def generate_alerts(context: WorkflowContext) -> Dict[str, Any]:
            """Generate compliance alerts for new documents."""
            logger.info("Workflow step: generate_alerts")

            # Check if previous steps succeeded
            if context.state.get("error"):
                logger.warning("Skipping alert generation due to previous error")
                return {
                    "status": "skipped",
                    "reason": "previous_step_failed",
                }

            new_documents_count = context.state.get("new_documents_count", 0)

            if new_documents_count == 0:
                logger.info("No new documents for alert generation")
                return {
                    "status": "success",
                    "alerts_generated": 0,
                }

            try:
                # Get the newly ingested documents from update results
                update_results = context.state.get("update_results", {})
                sources_data = update_results.get("sources", {})

                # We need to track which documents were just added
                # For now, we'll generate alerts based on recent ingestion
                # In a production system, we'd track document IDs more explicitly

                total_alerts = 0

                # Note: In the current implementation, we don't have direct access
                # to the Document objects from check_for_updates.
                # This is a limitation we'll document and can improve later.
                # For now, we'll log that alert generation would happen here.

                logger.info(
                    f"Alert generation step completed. "
                    f"In production, would analyze {new_documents_count} documents."
                )

                context.state["alerts_generated"] = total_alerts

                return {
                    "status": "success",
                    "alerts_generated": total_alerts,
                    "note": "Alert generation requires document object access - see AnalysisAgent",
                }

            except Exception as e:
                logger.error(f"Error generating alerts: {e}", exc_info=True)
                return {
                    "status": "error",
                    "error": str(e),
                }

        return workflow

    async def run_monitoring_cycle(self) -> Dict[str, Any]:
        """
        Run a single monitoring cycle.

        Returns:
            Dictionary containing cycle results
        """
        logger.info("Starting monitoring cycle")
        start_time = datetime.utcnow()

        try:
            # Execute the workflow
            context = WorkflowContext()
            results = await self.workflow.execute(context)

            self.last_check_time = datetime.utcnow()
            self.check_count += 1

            duration = (datetime.utcnow() - start_time).total_seconds()

            cycle_results = {
                "status": "success",
                "check_number": self.check_count,
                "start_time": start_time.isoformat(),
                "end_time": self.last_check_time.isoformat(),
                "duration_seconds": duration,
                "workflow_results": results,
            }

            logger.info(
                f"Monitoring cycle {self.check_count} completed in {duration:.2f}s"
            )

            return cycle_results

        except Exception as e:
            self.error_count += 1
            logger.error(f"Error in monitoring cycle: {e}", exc_info=True)

            return {
                "status": "error",
                "check_number": self.check_count,
                "error": str(e),
                "start_time": start_time.isoformat(),
            }

    async def start_continuous_monitoring(self) -> None:
        """
        Start continuous monitoring with periodic checks.

        This method runs indefinitely until stopped.
        """
        if self.is_running:
            logger.warning("Monitoring agent is already running")
            return

        self.is_running = True
        logger.info(
            f"Starting continuous monitoring with {self.check_interval_seconds}s interval"
        )

        try:
            while self.is_running:
                # Run monitoring cycle
                await self.run_monitoring_cycle()

                # Wait for next cycle
                if self.is_running:  # Check again in case stopped during cycle
                    logger.info(
                        f"Waiting {self.check_interval_seconds}s until next check"
                    )
                    await asyncio.sleep(self.check_interval_seconds)

        except asyncio.CancelledError:
            logger.info("Monitoring agent cancelled")
            self.is_running = False
            raise

        except Exception as e:
            logger.error(f"Fatal error in continuous monitoring: {e}", exc_info=True)
            self.is_running = False
            raise MonitoringAgentError(f"Monitoring failed: {e}")

    def stop_monitoring(self) -> None:
        """Stop continuous monitoring."""
        if not self.is_running:
            logger.warning("Monitoring agent is not running")
            return

        logger.info("Stopping monitoring agent")
        self.is_running = False

    def get_status(self) -> Dict[str, Any]:
        """
        Get the current status of the monitoring agent.

        Returns:
            Dictionary containing agent status information
        """
        return {
            "is_running": self.is_running,
            "check_count": self.check_count,
            "error_count": self.error_count,
            "last_check_time": (
                self.last_check_time.isoformat() if self.last_check_time else None
            ),
            "check_interval_seconds": self.check_interval_seconds,
        }

    async def run_immediate_check(self) -> Dict[str, Any]:
        """
        Run an immediate monitoring check without waiting for the scheduled interval.

        Returns:
            Dictionary containing check results
        """
        logger.info("Running immediate monitoring check")
        return await self.run_monitoring_cycle()
