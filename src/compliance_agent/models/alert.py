"""Alert-related data models."""

from datetime import datetime
from typing import List

from pydantic import BaseModel, Field


class ComplianceAlert(BaseModel):
    """Represents a compliance alert generated from regulatory changes."""

    id: str = Field(..., description="Unique identifier for the alert")
    severity: str = Field(
        ..., description="Alert severity: 'high', 'medium', or 'low'"
    )
    title: str = Field(..., description="Brief title of the alert")
    description: str = Field(..., description="Detailed description of the compliance issue")
    source_document_id: str = Field(
        ..., description="ID of the document that triggered the alert"
    )
    relevant_excerpts: List[str] = Field(
        default_factory=list,
        description="Relevant text excerpts from the source document",
    )
    impact_areas: List[str] = Field(
        default_factory=list,
        description="Areas of business or policy impacted by this alert",
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow, description="Timestamp when alert was created"
    )
    acknowledged: bool = Field(
        default=False, description="Whether the alert has been acknowledged"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "id": "alert_001",
                "severity": "high",
                "title": "New Underwriting Requirements for Commercial Properties",
                "description": "California has issued new requirements for commercial property underwriting...",
                "source_document_id": "state_bulletin_ca_2024_001",
                "relevant_excerpts": [
                    "All commercial properties must now include...",
                    "Effective immediately, underwriters shall...",
                ],
                "impact_areas": ["commercial_underwriting", "policy_issuance"],
                "created_at": "2024-01-15T10:30:00Z",
                "acknowledged": False,
            }
        }
