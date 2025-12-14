"""Alert notification service for delivering compliance alerts."""

import logging
from datetime import datetime
from typing import List, Optional

from ..models.alert import ComplianceAlert

logger = logging.getLogger(__name__)


class AlertNotifier:
    """Delivers compliance alerts through configured notification channels."""

    def __init__(
        self,
        notification_channels: Optional[List[str]] = None,
        log_level: str = "INFO",
    ):
        """
        Initialize the alert notifier.

        For the MVP, this uses log-based notifications. Future versions
        can add email, Slack, webhook, or other notification channels.

        Args:
            notification_channels: List of notification channels to use.
                                  Currently supports: ['log']
            log_level: Log level for alert notifications ('INFO', 'WARNING', 'ERROR').
        """
        self.notification_channels = notification_channels or ["log"]
        self.log_level = log_level.upper()

        # Validate log level
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if self.log_level not in valid_levels:
            logger.warning(
                f"Invalid log level '{log_level}', defaulting to INFO"
            )
            self.log_level = "INFO"

        logger.info(
            f"AlertNotifier initialized with channels: {self.notification_channels}, "
            f"log_level: {self.log_level}"
        )

    def notify(self, alert: ComplianceAlert) -> bool:
        """
        Send a notification for a single alert.

        Args:
            alert: ComplianceAlert object to notify about.

        Returns:
            True if notification was successful, False otherwise.
        """
        logger.debug(f"Sending notification for alert: {alert.id}")

        success = True

        for channel in self.notification_channels:
            try:
                if channel == "log":
                    self._notify_via_log(alert)
                else:
                    logger.warning(f"Unsupported notification channel: {channel}")
                    success = False
            except Exception as e:
                logger.error(f"Error sending notification via {channel}: {e}")
                success = False

        return success

    def notify_batch(self, alerts: List[ComplianceAlert]) -> dict:
        """
        Send notifications for multiple alerts.

        Args:
            alerts: List of ComplianceAlert objects to notify about.

        Returns:
            Dictionary with notification results:
            {
                'total': int,
                'successful': int,
                'failed': int,
                'failed_ids': List[str]
            }
        """
        if not alerts:
            logger.warning("No alerts provided to notify_batch")
            return {
                "total": 0,
                "successful": 0,
                "failed": 0,
                "failed_ids": [],
            }

        logger.info(f"Sending batch notification for {len(alerts)} alerts")

        results = {
            "total": len(alerts),
            "successful": 0,
            "failed": 0,
            "failed_ids": [],
        }

        for alert in alerts:
            if self.notify(alert):
                results["successful"] += 1
            else:
                results["failed"] += 1
                results["failed_ids"].append(alert.id)

        logger.info(
            f"Batch notification complete: {results['successful']} successful, "
            f"{results['failed']} failed"
        )

        return results

    def _notify_via_log(self, alert: ComplianceAlert) -> None:
        """
        Send notification via logging system.

        Args:
            alert: ComplianceAlert object to log.
        """
        # Format the alert message
        message = self._format_alert_message(alert)

        # Log at appropriate level based on severity
        if alert.severity == "high":
            log_func = logger.error
        elif alert.severity == "medium":
            log_func = logger.warning
        else:
            log_func = logger.info

        # Override with configured log level if specified
        if self.log_level == "ERROR":
            log_func = logger.error
        elif self.log_level == "WARNING":
            log_func = logger.warning
        elif self.log_level == "INFO":
            log_func = logger.info
        elif self.log_level == "DEBUG":
            log_func = logger.debug

        # Log the alert
        log_func(f"\n{'='*80}\n{message}\n{'='*80}")

    def _format_alert_message(self, alert: ComplianceAlert) -> str:
        """
        Format an alert into a human-readable message.

        Args:
            alert: ComplianceAlert object to format.

        Returns:
            Formatted alert message string.
        """
        lines = []

        # Header
        lines.append("🚨 COMPLIANCE ALERT 🚨")
        lines.append("")

        # Basic info
        lines.append(f"Alert ID: {alert.id}")
        lines.append(f"Severity: {alert.severity.upper()}")
        lines.append(f"Title: {alert.title}")
        lines.append(f"Created: {alert.created_at.strftime('%Y-%m-%d %H:%M:%S UTC')}")
        lines.append("")

        # Description
        lines.append("Description:")
        lines.append(f"  {alert.description}")
        lines.append("")

        # Source document
        lines.append(f"Source Document ID: {alert.source_document_id}")
        lines.append("")

        # Impact areas
        if alert.impact_areas:
            lines.append("Impact Areas:")
            for area in alert.impact_areas:
                lines.append(f"  • {area}")
            lines.append("")

        # Relevant excerpts
        if alert.relevant_excerpts:
            lines.append("Relevant Excerpts:")
            for i, excerpt in enumerate(alert.relevant_excerpts, 1):
                lines.append(f"  {i}. {excerpt}")
            lines.append("")

        # Status
        status = "✓ Acknowledged" if alert.acknowledged else "⚠ Pending Review"
        lines.append(f"Status: {status}")

        return "\n".join(lines)

    def format_alert_summary(self, alerts: List[ComplianceAlert]) -> str:
        """
        Format a summary of multiple alerts.

        Args:
            alerts: List of ComplianceAlert objects to summarize.

        Returns:
            Formatted summary string.
        """
        if not alerts:
            return "No alerts to display."

        lines = []
        lines.append("=" * 80)
        lines.append(f"COMPLIANCE ALERTS SUMMARY ({len(alerts)} alerts)")
        lines.append("=" * 80)
        lines.append("")

        # Group by severity
        by_severity = {"high": [], "medium": [], "low": []}
        for alert in alerts:
            severity = alert.severity.lower()
            if severity in by_severity:
                by_severity[severity].append(alert)

        # Display by severity (high first)
        for severity in ["high", "medium", "low"]:
            severity_alerts = by_severity[severity]
            if not severity_alerts:
                continue

            lines.append(f"{severity.upper()} SEVERITY ({len(severity_alerts)} alerts):")
            lines.append("-" * 80)

            for alert in severity_alerts:
                status_icon = "✓" if alert.acknowledged else "⚠"
                lines.append(
                    f"{status_icon} [{alert.id}] {alert.title}"
                )
                lines.append(f"   Created: {alert.created_at.strftime('%Y-%m-%d %H:%M')}")
                lines.append(f"   Impact: {', '.join(alert.impact_areas)}")
                lines.append("")

        lines.append("=" * 80)

        return "\n".join(lines)

    def send_summary_notification(self, alerts: List[ComplianceAlert]) -> bool:
        """
        Send a summary notification for multiple alerts.

        Args:
            alerts: List of ComplianceAlert objects to summarize.

        Returns:
            True if notification was successful, False otherwise.
        """
        if not alerts:
            logger.info("No alerts to send in summary notification")
            return True

        logger.info(f"Sending summary notification for {len(alerts)} alerts")

        summary = self.format_alert_summary(alerts)

        # Log the summary
        log_func = logger.info
        if self.log_level == "ERROR":
            log_func = logger.error
        elif self.log_level == "WARNING":
            log_func = logger.warning

        log_func(f"\n{summary}")

        return True

    def notify_high_severity_alerts(self, alerts: List[ComplianceAlert]) -> dict:
        """
        Send notifications only for high severity alerts.

        Args:
            alerts: List of ComplianceAlert objects to filter and notify.

        Returns:
            Dictionary with notification results.
        """
        high_severity_alerts = [
            alert for alert in alerts if alert.severity.lower() == "high"
        ]

        if not high_severity_alerts:
            logger.info("No high severity alerts to notify")
            return {
                "total": 0,
                "successful": 0,
                "failed": 0,
                "failed_ids": [],
            }

        logger.info(f"Notifying {len(high_severity_alerts)} high severity alerts")

        return self.notify_batch(high_severity_alerts)
