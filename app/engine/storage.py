"""Storage for graphs and runs (in-memory implementation)."""

from typing import Dict, List, Optional
import uuid

from app.engine.graph import WorkflowGraph
from app.models.schemas import ExecutionLogEntry


class GraphStorage:
    """In-memory storage for graphs and runs."""
    
    def __init__(self):
        self._graphs: Dict[str, WorkflowGraph] = {}
        self._runs: Dict[str, dict] = {}
        self._running_runs: Dict[str, dict] = {}
    
    def create_graph(self, graph: WorkflowGraph) -> str:
        graph_id = graph.graph_id
        self._graphs[graph_id] = graph
        return graph_id
    
    def get_graph(self, graph_id: str) -> Optional[WorkflowGraph]:
        return self._graphs.get(graph_id)
    
    def store_run(self, run_id: str, graph_id: str, initial_state: dict,
                  final_state: dict, execution_log: List[ExecutionLogEntry], status: str):
        self._runs[run_id] = {
            "run_id": run_id,
            "graph_id": graph_id,
            "initial_state": initial_state,
            "final_state": final_state,
            "execution_log": execution_log,
            "status": status
        }
    
    def get_run(self, run_id: str) -> Optional[dict]:
        return self._runs.get(run_id)
    
    def generate_run_id(self) -> str:
        return str(uuid.uuid4())
    
    def mark_run_running(self, run_id: str, graph_id: str, initial_state: dict):
        self._running_runs[run_id] = {
            "run_id": run_id,
            "graph_id": graph_id,
            "initial_state": initial_state,
            "status": "running",
            "execution_log": []
        }
    
    def update_running_run(self, run_id: str, log_entry):
        if run_id in self._running_runs:
            from app.models.schemas import ExecutionLogEntry
            if isinstance(log_entry, ExecutionLogEntry):
                log_dict = {
                    "node_name": log_entry.node_name,
                    "timestamp": log_entry.timestamp,
                    "state_snapshot": log_entry.state_snapshot
                }
                self._running_runs[run_id]["execution_log"].append(log_dict)
            else:
                self._running_runs[run_id]["execution_log"].append(log_entry)
    
    def finish_running_run(self, run_id: str, final_state: dict, execution_log: List[ExecutionLogEntry], status: str):
        if run_id in self._running_runs:
            run_data = self._running_runs.pop(run_id)
            self.store_run(
                run_id=run_id,
                graph_id=run_data["graph_id"],
                initial_state=run_data["initial_state"],
                final_state=final_state,
                execution_log=execution_log,
                status=status
            )
    
    def get_running_run(self, run_id: str) -> Optional[dict]:
        return self._running_runs.get(run_id)


graph_storage = GraphStorage()

