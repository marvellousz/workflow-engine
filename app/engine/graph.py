"""Core graph engine for workflow execution."""

import time
import asyncio
from typing import Any, Dict, List, Optional, Set, Tuple, Callable
from collections import defaultdict

from app.engine.state import WorkflowState
from app.engine.tools import tool_registry
from app.engine.condition import evaluate_condition
from app.models.schemas import NodeDefinition, EdgeDefinition, ExecutionLogEntry


class GraphNode:
    """Represents a node in the workflow graph."""
    
    def __init__(self, name: str, function_name: str, condition: Optional[str] = None):
        self.name = name
        self.function_name = function_name
        self.condition = condition
        self._function = None
    
    def get_function(self):
        if self._function is None:
            self._function = tool_registry.get(self.function_name)
        return self._function
    
    def execute(self, state: WorkflowState) -> None:
        func = self.get_function()
        result = func(state)
        if isinstance(result, dict):
            state.update(result)
    
    async def execute_async(self, state: WorkflowState) -> None:
        func = self.get_function()
        if asyncio.iscoroutinefunction(func):
            result = await func(state)
        else:
            result = await asyncio.to_thread(func, state)
        if isinstance(result, dict):
            state.update(result)


class WorkflowGraph:
    """Represents a workflow graph with nodes and edges."""
    
    def __init__(self, graph_id: str, nodes: List[NodeDefinition], 
                 edges: List[EdgeDefinition], entry_node: str):
        self.graph_id = graph_id
        self.entry_node = entry_node
        
        self.nodes: Dict[str, GraphNode] = {}
        for node_def in nodes:
            self.nodes[node_def.name] = GraphNode(
                node_def.name,
                node_def.function,
                node_def.condition
            )
        
        self.edges: Dict[str, List[EdgeDefinition]] = defaultdict(list)
        for edge in edges:
            self.edges[edge.from_node].append(edge)
        
        self._validate()
    
    def _validate(self):
        if self.entry_node not in self.nodes:
            raise ValueError(f"Entry node '{self.entry_node}' not found in nodes")
        
        for edge in self.edges.values():
            for e in edge:
                if e.from_node not in self.nodes:
                    raise ValueError(f"Edge references unknown node '{e.from_node}'")
                if e.to_node not in self.nodes:
                    raise ValueError(f"Edge references unknown node '{e.to_node}'")


class GraphExecutor:
    """Executes workflow graphs."""
    
    def __init__(self, max_iterations: int = 1000):
        self.max_iterations = max_iterations
    
    def execute(self, graph: WorkflowGraph, initial_state: Dict[str, Any], 
                log_callback=None) -> Tuple[Dict[str, Any], List[ExecutionLogEntry], str]:
        """
        Execute a workflow graph.
        
        Args:
            graph: Workflow graph to execute
            initial_state: Initial state dictionary
            log_callback: Optional callback function(log_entry) called for each log entry
        
        Returns:
            Tuple of (final_state, execution_log, status)
        """
        state = WorkflowState(initial_state)
        execution_log: List[ExecutionLogEntry] = []
        current_node_name = graph.entry_node
        visited_nodes: Set[str] = set()
        iteration_count = 0
        previous_quality_score = None
        loop_iteration_count = 0
        max_loop_iterations = 5
        recent_nodes: List[str] = []
        max_recent_nodes = 10
        
        try:
            while current_node_name and iteration_count < self.max_iterations:
                iteration_count += 1
                
                if current_node_name not in graph.nodes:
                    raise ValueError(f"Node '{current_node_name}' not found in graph")
                
                node = graph.nodes[current_node_name]
                
                if node.condition:
                    if not evaluate_condition(node.condition, state.to_dict()):
                        current_node_name = self._get_next_node(graph, current_node_name, state)
                        continue
                
                node.execute(state)
                
                log_entry = ExecutionLogEntry(
                    node_name=current_node_name,
                    timestamp=time.time(),
                    state_snapshot=state.to_dict()
                )
                execution_log.append(log_entry)
                
                if log_callback:
                    log_callback(log_entry)
                
                recent_nodes.append(current_node_name)
                if len(recent_nodes) > max_recent_nodes:
                    recent_nodes.pop(0)
                
                if len(recent_nodes) >= 6:
                    last_three = recent_nodes[-3:]
                    prev_three = recent_nodes[-6:-3]
                    if last_three == prev_three:
                        state.set("warning", f"Cycle detected: repeating 3-node sequence {last_three}")
                        break
                    if len(recent_nodes) >= 8:
                        last_four = recent_nodes[-4:]
                        prev_four = recent_nodes[-8:-4]
                        if last_four == prev_four:
                            state.set("warning", f"Cycle detected: repeating 4-node sequence {last_four}")
                            break
                
                current_quality_score = state.get("quality_score")
                if current_quality_score is not None:
                    if previous_quality_score is not None:
                        if abs(current_quality_score - previous_quality_score) < 0.001:
                            loop_iteration_count += 1
                            if loop_iteration_count >= max_loop_iterations:
                                state.set("warning", f"Loop detected: quality score unchanged after {max_loop_iterations} iterations")
                                break
                        else:
                            loop_iteration_count = 0
                    previous_quality_score = current_quality_score
                
                visited_nodes.add(current_node_name)
                
                current_node_name = self._get_next_node(graph, current_node_name, state)
                
                if not current_node_name:
                    break
            
            if iteration_count >= self.max_iterations:
                status = "failed"
                state.set("error", "Maximum iterations reached - possible infinite loop")
            elif state.get("warning"):
                status = "completed"
            else:
                status = "completed"
            
            return state.to_dict(), execution_log, status
            
        except Exception as e:
            state.set("error", str(e))
            log_entry = ExecutionLogEntry(
                node_name=current_node_name or "unknown",
                timestamp=time.time(),
                state_snapshot=state.to_dict()
            )
            execution_log.append(log_entry)
            return state.to_dict(), execution_log, "failed"
    
    async def execute_async(self, graph: WorkflowGraph, initial_state: Dict[str, Any],
                           log_callback=None) -> Tuple[Dict[str, Any], List[ExecutionLogEntry], str]:
        """
        Execute a workflow graph asynchronously.
        
        Args:
            graph: Workflow graph to execute
            initial_state: Initial state dictionary
            log_callback: Optional async callback function(log_entry) called for each log entry
        
        Returns:
            Tuple of (final_state, execution_log, status)
        """
        state = WorkflowState(initial_state)
        execution_log: List[ExecutionLogEntry] = []
        current_node_name = graph.entry_node
        visited_nodes: Set[str] = set()
        iteration_count = 0
        previous_quality_score = None
        loop_iteration_count = 0
        max_loop_iterations = 5
        recent_nodes: List[str] = []
        max_recent_nodes = 10
        
        try:
            while current_node_name and iteration_count < self.max_iterations:
                iteration_count += 1
                
                if current_node_name not in graph.nodes:
                    raise ValueError(f"Node '{current_node_name}' not found in graph")
                
                node = graph.nodes[current_node_name]
                
                if node.condition:
                    if not evaluate_condition(node.condition, state.to_dict()):
                        current_node_name = self._get_next_node(graph, current_node_name, state)
                        continue
                
                await node.execute_async(state)
                
                log_entry = ExecutionLogEntry(
                    node_name=current_node_name,
                    timestamp=time.time(),
                    state_snapshot=state.to_dict()
                )
                execution_log.append(log_entry)
                
                if log_callback:
                    if asyncio.iscoroutinefunction(log_callback):
                        await log_callback(log_entry)
                    else:
                        log_callback(log_entry)
                
                recent_nodes.append(current_node_name)
                if len(recent_nodes) > max_recent_nodes:
                    recent_nodes.pop(0)
                
                if len(recent_nodes) >= 6:
                    last_three = recent_nodes[-3:]
                    prev_three = recent_nodes[-6:-3]
                    if last_three == prev_three:
                        state.set("warning", f"Cycle detected: repeating 3-node sequence {last_three}")
                        break
                    if len(recent_nodes) >= 8:
                        last_four = recent_nodes[-4:]
                        prev_four = recent_nodes[-8:-4]
                        if last_four == prev_four:
                            state.set("warning", f"Cycle detected: repeating 4-node sequence {last_four}")
                            break
                
                current_quality_score = state.get("quality_score")
                if current_quality_score is not None:
                    if previous_quality_score is not None:
                        if abs(current_quality_score - previous_quality_score) < 0.001:
                            loop_iteration_count += 1
                            if loop_iteration_count >= max_loop_iterations:
                                state.set("warning", f"Loop detected: quality score unchanged after {max_loop_iterations} iterations")
                                break
                        else:
                            loop_iteration_count = 0
                    previous_quality_score = current_quality_score
                
                visited_nodes.add(current_node_name)
                
                current_node_name = self._get_next_node(graph, current_node_name, state)
                
                if not current_node_name:
                    break
            
            if iteration_count >= self.max_iterations:
                status = "failed"
                state.set("error", "Maximum iterations reached - possible infinite loop")
            elif state.get("warning"):
                status = "completed"
            else:
                status = "completed"
            
            return state.to_dict(), execution_log, status
            
        except Exception as e:
            state.set("error", str(e))
            log_entry = ExecutionLogEntry(
                node_name=current_node_name or "unknown",
                timestamp=time.time(),
                state_snapshot=state.to_dict()
            )
            execution_log.append(log_entry)
            return state.to_dict(), execution_log, "failed"
    
    def _get_next_node(self, graph: WorkflowGraph, current_node: str, state: WorkflowState) -> Optional[str]:
        """Determine the next node to execute based on edges and conditions."""
        edges = graph.edges.get(current_node, [])
        
        if not edges:
            return None
        
        if len(edges) == 1:
            edge = edges[0]
            if edge.condition:
                if evaluate_condition(edge.condition, state.to_dict()):
                    return edge.to_node
                else:
                    return None
            return edge.to_node
        
        for edge in edges:
            if not edge.condition:
                return edge.to_node
            if evaluate_condition(edge.condition, state.to_dict()):
                return edge.to_node
        
        return None

