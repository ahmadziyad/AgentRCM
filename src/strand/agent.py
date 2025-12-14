"""Base agent class for Strand SDK."""

import logging
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class Agent:
    """
    Base class for Strand agents.
    
    Agents encapsulate specific behaviors and can be composed into workflows.
    This is a minimal implementation that provides the foundation for agent-based systems.
    """

    def __init__(self, name: str, description: Optional[str] = None):
        """
        Initialize an agent.
        
        Args:
            name: Name of the agent
            description: Optional description of the agent's purpose
        """
        self.name = name
        self.description = description or f"Agent: {name}"
        self.metadata: Dict[str, Any] = {}
        
        logger.info(f"Agent '{name}' initialized")

    async def execute(self, *args, **kwargs) -> Any:
        """
        Execute the agent's primary function.
        
        This method should be overridden by subclasses to implement
        specific agent behavior.
        
        Args:
            *args: Positional arguments
            **kwargs: Keyword arguments
            
        Returns:
            Result of agent execution
        """
        raise NotImplementedError(
            f"Agent '{self.name}' must implement the execute method"
        )

    def __repr__(self) -> str:
        """String representation of the agent."""
        return f"Agent(name='{self.name}')"
