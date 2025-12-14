"""Configuration data models."""

from pathlib import Path
from typing import Any, Dict, List

import yaml
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings


class DocumentSourceConfig(BaseModel):
    """Configuration for a document source."""

    source_type: str = Field(
        ..., description="Type of source: 'state_bulletin', 'alta', or 'underwriting_manual'"
    )
    enabled: bool = Field(default=True, description="Whether this source is enabled")
    check_interval_hours: int = Field(
        default=24, description="How often to check for updates (in hours)"
    )
    config: Dict[str, Any] = Field(
        default_factory=dict, description="Source-specific configuration"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "source_type": "state_bulletin",
                "enabled": True,
                "check_interval_hours": 24,
                "config": {
                    "states": ["CA", "TX", "NY"],
                    "data_path": "data/samples/state_bulletins",
                },
            }
        }


class AgentConfig(BaseSettings):
    """Main configuration for the compliance monitoring agent."""

    embedding_model: str = Field(
        default="all-MiniLM-L6-v2",
        description="Sentence transformer model for embeddings",
    )
    vector_db_path: str = Field(
        default="./data/chroma", description="Path to ChromaDB storage"
    )
    chunk_size: int = Field(
        default=512, description="Size of document chunks in tokens"
    )
    chunk_overlap: int = Field(
        default=50, description="Overlap between chunks in tokens"
    )
    alert_threshold: float = Field(
        default=0.7,
        description="Similarity threshold for generating alerts (0-1)",
    )
    document_sources: List[DocumentSourceConfig] = Field(
        default_factory=list, description="List of document source configurations"
    )

    class Config:
        env_prefix = "COMPLIANCE_AGENT_"
        case_sensitive = False

    @classmethod
    def from_yaml(cls, config_path: str | Path) -> "AgentConfig":
        """Load configuration from a YAML file.

        Args:
            config_path: Path to the YAML configuration file

        Returns:
            AgentConfig instance

        Raises:
            FileNotFoundError: If the config file doesn't exist
            yaml.YAMLError: If the YAML is invalid
        """
        config_path = Path(config_path)
        if not config_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")

        with open(config_path, "r", encoding="utf-8") as f:
            config_data = yaml.safe_load(f)

        return cls(**config_data)

    def to_yaml(self, config_path: str | Path) -> None:
        """Save configuration to a YAML file.

        Args:
            config_path: Path where to save the YAML configuration file
        """
        config_path = Path(config_path)
        config_path.parent.mkdir(parents=True, exist_ok=True)

        config_dict = self.model_dump()
        with open(config_path, "w", encoding="utf-8") as f:
            yaml.dump(config_dict, f, default_flow_style=False, sort_keys=False)


def create_default_config() -> AgentConfig:
    """Create a default configuration with sample document sources.

    Returns:
        AgentConfig with default settings and sample sources
    """
    return AgentConfig(
        embedding_model="all-MiniLM-L6-v2",
        vector_db_path="./data/chroma",
        chunk_size=512,
        chunk_overlap=50,
        alert_threshold=0.7,
        document_sources=[
            DocumentSourceConfig(
                source_type="state_bulletin",
                enabled=True,
                check_interval_hours=24,
                config={
                    "states": ["CA", "TX", "NY", "FL"],
                    "data_path": "data/samples/state_bulletins",
                },
            ),
            DocumentSourceConfig(
                source_type="alta",
                enabled=True,
                check_interval_hours=24,
                config={
                    "data_path": "data/samples/alta_updates",
                },
            ),
            DocumentSourceConfig(
                source_type="underwriting_manual",
                enabled=True,
                check_interval_hours=168,  # Weekly
                config={
                    "data_path": "data/samples/underwriting_manuals",
                },
            ),
        ],
    )
