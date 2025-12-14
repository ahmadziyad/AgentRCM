"""Alert storage and retrieval service."""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from ..models.alert import ComplianceAlert

logger = logging.getLogger(__name__)


class AlertStore:
    """Manages storage and retrieval of compliance alerts."""

    def __init__(self, storage_path: str = "./data/alerts.json"):
        """
        Initialize the alert store.

        Args:
            storage_path: Path to the JSON file for storing alerts.
        """
        self.storage_path = Path(storage_path)
        self._ensure_storage_exists()

        logger.info(f"AlertStore initialized with storage path: {storage_path}")

    def _ensure_storage_exists(self) -> None:
        """Ensure the storage directory and file exist."""
        # Create directory if it doesn't exist
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)

        # Create empty file if it doesn't exist
        if not self.storage_path.exists():
            self._write_alerts([])
            logger.info(f"Created new alert storage file: {self.storage_path}")

    def _read_alerts(self) -> List[dict]:
        """
        Read alerts from storage.

        Returns:
            List of alert dictionaries.
        """
        try:
            with open(self.storage_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except json.JSONDecodeError as e:
            logger.error(f"Error decoding alerts JSON: {e}")
            return []
        except Exception as e:
            logger.error(f"Error reading alerts: {e}")
            return []

    def _write_alerts(self, alerts: List[dict]) -> None:
        """
        Write alerts to storage.

        Args:
            alerts: List of alert dictionaries to write.
        """
        try:
            with open(self.storage_path, "w", encoding="utf-8") as f:
                json.dump(alerts, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Error writing alerts: {e}")
            raise

    def save_alert(self, alert: ComplianceAlert) -> None:
        """
        Save a single alert to storage.

        Args:
            alert: ComplianceAlert object to save.
        """
        logger.info(f"Saving alert: {alert.id}")

        # Read existing alerts
        alerts = self._read_alerts()

        # Convert alert to dict
        alert_dict = alert.model_dump()

        # Check if alert already exists (by ID)
        existing_index = None
        for i, existing_alert in enumerate(alerts):
            if existing_alert.get("id") == alert.id:
                existing_index = i
                break

        if existing_index is not None:
            # Update existing alert
            alerts[existing_index] = alert_dict
            logger.debug(f"Updated existing alert: {alert.id}")
        else:
            # Add new alert
            alerts.append(alert_dict)
            logger.debug(f"Added new alert: {alert.id}")

        # Write back to storage
        self._write_alerts(alerts)

    def save_alerts(self, alerts: List[ComplianceAlert]) -> None:
        """
        Save multiple alerts to storage.

        Args:
            alerts: List of ComplianceAlert objects to save.
        """
        if not alerts:
            logger.warning("No alerts provided to save_alerts")
            return

        logger.info(f"Saving {len(alerts)} alerts")

        for alert in alerts:
            self.save_alert(alert)

    def get_alert_by_id(self, alert_id: str) -> Optional[ComplianceAlert]:
        """
        Retrieve an alert by its ID.

        Args:
            alert_id: The unique identifier of the alert.

        Returns:
            ComplianceAlert object if found, None otherwise.
        """
        alerts = self._read_alerts()

        for alert_dict in alerts:
            if alert_dict.get("id") == alert_id:
                try:
                    return ComplianceAlert(**alert_dict)
                except Exception as e:
                    logger.error(f"Error parsing alert {alert_id}: {e}")
                    return None

        logger.debug(f"Alert not found: {alert_id}")
        return None

    def get_recent_alerts(self, limit: int = 10) -> List[ComplianceAlert]:
        """
        Retrieve the most recent alerts.

        Args:
            limit: Maximum number of alerts to return.

        Returns:
            List of ComplianceAlert objects, ordered by creation time (newest first).
        """
        logger.info(f"Retrieving recent alerts (limit={limit})")

        alerts = self._read_alerts()

        # Sort by created_at (newest first)
        try:
            sorted_alerts = sorted(
                alerts,
                key=lambda x: datetime.fromisoformat(
                    x.get("created_at", "1970-01-01T00:00:00")
                ),
                reverse=True,
            )
        except Exception as e:
            logger.error(f"Error sorting alerts: {e}")
            sorted_alerts = alerts

        # Convert to ComplianceAlert objects
        result = []
        for alert_dict in sorted_alerts[:limit]:
            try:
                alert = ComplianceAlert(**alert_dict)
                result.append(alert)
            except Exception as e:
                logger.error(f"Error parsing alert: {e}")
                continue

        logger.info(f"Retrieved {len(result)} recent alerts")
        return result

    def get_alerts_by_severity(
        self, severity: str, limit: Optional[int] = None
    ) -> List[ComplianceAlert]:
        """
        Retrieve alerts filtered by severity level.

        Args:
            severity: Severity level to filter by ('high', 'medium', 'low').
            limit: Optional maximum number of alerts to return.

        Returns:
            List of ComplianceAlert objects matching the severity level.
        """
        logger.info(f"Retrieving alerts by severity: {severity} (limit={limit})")

        alerts = self._read_alerts()

        # Filter by severity
        filtered_alerts = [
            alert_dict
            for alert_dict in alerts
            if alert_dict.get("severity", "").lower() == severity.lower()
        ]

        # Sort by created_at (newest first)
        try:
            sorted_alerts = sorted(
                filtered_alerts,
                key=lambda x: datetime.fromisoformat(
                    x.get("created_at", "1970-01-01T00:00:00")
                ),
                reverse=True,
            )
        except Exception as e:
            logger.error(f"Error sorting alerts: {e}")
            sorted_alerts = filtered_alerts

        # Apply limit if specified
        if limit is not None:
            sorted_alerts = sorted_alerts[:limit]

        # Convert to ComplianceAlert objects
        result = []
        for alert_dict in sorted_alerts:
            try:
                alert = ComplianceAlert(**alert_dict)
                result.append(alert)
            except Exception as e:
                logger.error(f"Error parsing alert: {e}")
                continue

        logger.info(f"Retrieved {len(result)} alerts with severity={severity}")
        return result

    def get_unacknowledged_alerts(self, limit: Optional[int] = None) -> List[ComplianceAlert]:
        """
        Retrieve alerts that have not been acknowledged.

        Args:
            limit: Optional maximum number of alerts to return.

        Returns:
            List of unacknowledged ComplianceAlert objects.
        """
        logger.info(f"Retrieving unacknowledged alerts (limit={limit})")

        alerts = self._read_alerts()

        # Filter unacknowledged
        unacknowledged = [
            alert_dict
            for alert_dict in alerts
            if not alert_dict.get("acknowledged", False)
        ]

        # Sort by created_at (newest first)
        try:
            sorted_alerts = sorted(
                unacknowledged,
                key=lambda x: datetime.fromisoformat(
                    x.get("created_at", "1970-01-01T00:00:00")
                ),
                reverse=True,
            )
        except Exception as e:
            logger.error(f"Error sorting alerts: {e}")
            sorted_alerts = unacknowledged

        # Apply limit if specified
        if limit is not None:
            sorted_alerts = sorted_alerts[:limit]

        # Convert to ComplianceAlert objects
        result = []
        for alert_dict in sorted_alerts:
            try:
                alert = ComplianceAlert(**alert_dict)
                result.append(alert)
            except Exception as e:
                logger.error(f"Error parsing alert: {e}")
                continue

        logger.info(f"Retrieved {len(result)} unacknowledged alerts")
        return result

    def acknowledge_alert(self, alert_id: str) -> bool:
        """
        Mark an alert as acknowledged.

        Args:
            alert_id: ID of the alert to acknowledge.

        Returns:
            True if the alert was found and acknowledged, False otherwise.
        """
        logger.info(f"Acknowledging alert: {alert_id}")

        alerts = self._read_alerts()

        # Find and update the alert
        found = False
        for alert_dict in alerts:
            if alert_dict.get("id") == alert_id:
                alert_dict["acknowledged"] = True
                found = True
                break

        if found:
            self._write_alerts(alerts)
            logger.info(f"Alert acknowledged: {alert_id}")
            return True
        else:
            logger.warning(f"Alert not found for acknowledgment: {alert_id}")
            return False

    def get_alerts_by_source(
        self, source_document_id: str
    ) -> List[ComplianceAlert]:
        """
        Retrieve all alerts generated from a specific source document.

        Args:
            source_document_id: ID of the source document.

        Returns:
            List of ComplianceAlert objects from the specified source.
        """
        logger.info(f"Retrieving alerts by source: {source_document_id}")

        alerts = self._read_alerts()

        # Filter by source document
        filtered_alerts = [
            alert_dict
            for alert_dict in alerts
            if alert_dict.get("source_document_id") == source_document_id
        ]

        # Convert to ComplianceAlert objects
        result = []
        for alert_dict in filtered_alerts:
            try:
                alert = ComplianceAlert(**alert_dict)
                result.append(alert)
            except Exception as e:
                logger.error(f"Error parsing alert: {e}")
                continue

        logger.info(f"Retrieved {len(result)} alerts from source {source_document_id}")
        return result

    def get_all_alerts(self) -> List[ComplianceAlert]:
        """
        Retrieve all alerts from storage.

        Returns:
            List of all ComplianceAlert objects.
        """
        logger.info("Retrieving all alerts")

        alerts = self._read_alerts()

        # Convert to ComplianceAlert objects
        result = []
        for alert_dict in alerts:
            try:
                alert = ComplianceAlert(**alert_dict)
                result.append(alert)
            except Exception as e:
                logger.error(f"Error parsing alert: {e}")
                continue

        logger.info(f"Retrieved {len(result)} total alerts")
        return result

    def delete_alert(self, alert_id: str) -> bool:
        """
        Delete an alert from storage.

        Args:
            alert_id: ID of the alert to delete.

        Returns:
            True if the alert was found and deleted, False otherwise.
        """
        logger.info(f"Deleting alert: {alert_id}")

        alerts = self._read_alerts()

        # Filter out the alert to delete
        original_count = len(alerts)
        alerts = [alert for alert in alerts if alert.get("id") != alert_id]

        if len(alerts) < original_count:
            self._write_alerts(alerts)
            logger.info(f"Alert deleted: {alert_id}")
            return True
        else:
            logger.warning(f"Alert not found for deletion: {alert_id}")
            return False

    def clear_all_alerts(self) -> None:
        """
        Clear all alerts from storage.

        Warning: This operation cannot be undone.
        """
        logger.warning("Clearing all alerts from storage")
        self._write_alerts([])
        logger.info("All alerts cleared")

    def get_stats(self) -> dict:
        """
        Get statistics about stored alerts.

        Returns:
            Dictionary with alert statistics.
        """
        alerts = self._read_alerts()

        stats = {
            "total_alerts": len(alerts),
            "by_severity": {"high": 0, "medium": 0, "low": 0},
            "acknowledged": 0,
            "unacknowledged": 0,
        }

        for alert_dict in alerts:
            severity = alert_dict.get("severity", "").lower()
            if severity in stats["by_severity"]:
                stats["by_severity"][severity] += 1

            if alert_dict.get("acknowledged", False):
                stats["acknowledged"] += 1
            else:
                stats["unacknowledged"] += 1

        return stats
