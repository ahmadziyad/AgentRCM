"""Workflow orchestration for Strand agents."""

import asyncio
import logging
from typing import Any, Callable, Dict, List, Optional, Set
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


class WorkflowContext:
    """
    Context object that maintains state across workflow steps.
    
    The context allows steps to share data and track workflow execution state.
    """

    def __init__(self):
        """Initialize workflow context."""
        self.state: Dict[str, Any] = {}
        self.metadata: Dict[str, Any] = {}
        self.errors: List[Exception] = []

    def set(self, key: str, value: Any) -> None:
        """Set a value in the context state."""
        self.state[key] = value

    def get(self, key: str, default: Any = None) -> Any:
        """Get a value from the context state."""
        return self.state.get(key, default)

    def has_error(self) -> bool:
        """Check if any errors have been recorded."""
        return len(self.errors) > 0 or "error" in self.state

    def add_error(self, error: Exception) -> None:
        """Add an error to the context."""
        self.errors.append(error)


@dataclass
class WorkflowStep:
    """
    Represents a single step in a workflow.
    
    Attributes:
        name: Unique name for the step
        func: Async function to execute
        depends_on: List of step names this step depends on
    """

    name: str
    func: Callable
    depends_on: List[str] = field(default_factory=list)


class Workflow:
    """
    Workflow orchestrator that manages execution of multiple steps with dependencies.
    
    Workflows allow you to define a series of steps that execute in order,
    with support for dependencies between steps and error handling.
    """

    def __init__(self, name: str):
        """
        Initialize a workflow.
        
        Args:
            name: Name of the workflow
        """
        self.name = name
        self.steps: Dict[str, WorkflowStep] = {}
        self._execution_order: Optional[List[str]] = None
        logger.info(f"Workflow '{name}' initialized")

    def step(
        self, 
        name: Optional[str] = None, 
        depends_on: Optional[List[str]] = None
    ) -> Callable:
        """
        Decorator to register a step in the workflow.
        
        Args:
            name: Optional name for the step (defaults to function name)
            depends_on: Optional list of step names this step depends on
            
        Returns:
            Decorator function
            
        Example:
            @workflow.step(name="process_data", depends_on=["fetch_data"])
            async def process_data(context: WorkflowContext) -> Dict[str, Any]:
                # Process data
                return {"status": "success"}
        """
        def decorator(func: Callable) -> Callable:
            step_name = name or func.__name__
            step_depends_on = depends_on or []
            
            # Validate dependencies exist
            for dep in step_depends_on:
                if dep not in self.steps and dep != step_name:
                    # Dependency might be added later, so we'll validate at execution time
                    pass
            
            self.steps[step_name] = WorkflowStep(
                name=step_name,
                func=func,
                depends_on=step_depends_on,
            )
            
            logger.debug(
                f"Registered step '{step_name}' in workflow '{self.name}' "
                f"with dependencies: {step_depends_on}"
            )
            
            # Invalidate execution order cache
            self._execution_order = None
            
            return func
        
        return decorator

    def _compute_execution_order(self) -> List[str]:
        """
        Compute the execution order of steps based on dependencies.
        
        Uses topological sort to determine the correct order.
        
        Returns:
            List of step names in execution order
            
        Raises:
            ValueError: If circular dependencies are detected
        """
        if self._execution_order is not None:
            return self._execution_order
        
        # Build dependency graph
        in_degree: Dict[str, int] = {name: 0 for name in self.steps}
        adjacency: Dict[str, List[str]] = {name: [] for name in self.steps}
        
        for step_name, step in self.steps.items():
            for dep in step.depends_on:
                if dep not in self.steps:
                    raise ValueError(
                        f"Step '{step_name}' depends on unknown step '{dep}'"
                    )
                adjacency[dep].append(step_name)
                in_degree[step_name] += 1
        
        # Topological sort using Kahn's algorithm
        queue = [name for name, degree in in_degree.items() if degree == 0]
        execution_order = []
        
        while queue:
            # Sort to ensure deterministic order when multiple steps have no dependencies
            queue.sort()
            current = queue.pop(0)
            execution_order.append(current)
            
            for neighbor in adjacency[current]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)
        
        # Check for circular dependencies
        if len(execution_order) != len(self.steps):
            raise ValueError(
                f"Circular dependency detected in workflow '{self.name}'"
            )
        
        self._execution_order = execution_order
        logger.debug(f"Computed execution order for '{self.name}': {execution_order}")
        
        return execution_order

    async def execute(self, context: WorkflowContext) -> Dict[str, Any]:
        """
        Execute the workflow with the given context.
        
        Args:
            context: WorkflowContext to use for execution
            
        Returns:
            Dictionary mapping step names to their results
            
        Raises:
            Exception: If a critical error occurs during execution
        """
        logger.info(f"Starting execution of workflow '{self.name}'")
        
        if not self.steps:
            logger.warning(f"Workflow '{self.name}' has no steps")
            return {}
        
        # Compute execution order
        try:
            execution_order = self._compute_execution_order()
        except ValueError as e:
            logger.error(f"Failed to compute execution order: {e}")
            raise
        
        results: Dict[str, Any] = {}
        
        # Execute steps in order
        for step_name in execution_order:
            step = self.steps[step_name]
            
            logger.info(f"Executing step '{step_name}' in workflow '{self.name}'")
            
            try:
                # Check if dependencies succeeded
                should_skip = False
                for dep in step.depends_on:
                    dep_result = results.get(dep, {})
                    if isinstance(dep_result, dict) and dep_result.get("status") == "error":
                        logger.warning(
                            f"Skipping step '{step_name}' due to failed dependency '{dep}'"
                        )
                        should_skip = True
                        break
                
                if should_skip:
                    results[step_name] = {
                        "status": "skipped",
                        "reason": "dependency_failed"
                    }
                    continue
                
                # Execute the step
                result = await step.func(context)
                results[step_name] = result
                
                logger.info(
                    f"Step '{step_name}' completed with status: "
                    f"{result.get('status', 'unknown') if isinstance(result, dict) else 'success'}"
                )
                
            except Exception as e:
                logger.error(
                    f"Error executing step '{step_name}': {e}",
                    exc_info=True
                )
                context.add_error(e)
                results[step_name] = {
                    "status": "error",
                    "error": str(e),
                    "error_type": type(e).__name__
                }
                
                # Continue with next steps (they may be skipped based on dependencies)
        
        logger.info(
            f"Workflow '{self.name}' execution completed. "
            f"Steps: {len(results)}, Errors: {len(context.errors)}"
        )
        
        return results

    def get_step_names(self) -> List[str]:
        """Get list of all step names in the workflow."""
        return list(self.steps.keys())

    def get_step(self, name: str) -> Optional[WorkflowStep]:
        """Get a specific step by name."""
        return self.steps.get(name)

    def __repr__(self) -> str:
        """String representation of the workflow."""
        return f"Workflow(name='{self.name}', steps={len(self.steps)})"
