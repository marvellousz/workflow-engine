"""Pydantic models for API requests and responses."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class NodeDefinition(BaseModel):
    """Definition of a node in the workflow."""
    name: str = Field(..., description="Unique name of the node")
    function: str = Field(..., description="Name of the function to execute")
    condition: Optional[str] = Field(None, description="Optional condition expression for branching")


class EdgeDefinition(BaseModel):
    """Definition of an edge connecting nodes."""
    from_node: str = Field(..., description="Source node name")
    to_node: str = Field(..., description="Target node name")
    condition: Optional[str] = Field(None, description="Optional condition for conditional routing")


class GraphDefinition(BaseModel):
    """Definition of a complete workflow graph."""
    nodes: List[NodeDefinition] = Field(..., description="List of nodes in the graph")
    edges: List[EdgeDefinition] = Field(..., description="List of edges connecting nodes")
    entry_node: str = Field(..., description="Name of the entry node")


class CreateGraphRequest(BaseModel):
    """Request to create a new graph."""
    graph: GraphDefinition


class CreateGraphResponse(BaseModel):
    """Response after creating a graph."""
    graph_id: str


class RunGraphRequest(BaseModel):
    """Request to run a graph."""
    graph_id: str
    initial_state: Dict[str, Any] = Field(default_factory=dict)


class ExecutionLogEntry(BaseModel):
    """Single entry in the execution log."""
    node_name: str
    timestamp: float
    state_snapshot: Dict[str, Any]


class RunGraphResponse(BaseModel):
    """Response after running a graph."""
    run_id: str
    final_state: Dict[str, Any]
    execution_log: List[ExecutionLogEntry]
    status: str = Field(..., description="Status: 'completed', 'failed', or 'running'")


class StateResponse(BaseModel):
    """Response for getting workflow state."""
    run_id: str
    current_state: Dict[str, Any]
    current_node: Optional[str] = None
    status: str

