"""State management for workflow execution."""

from typing import Any, Dict
from copy import deepcopy


class WorkflowState:
    """Represents the shared state that flows through workflow nodes."""
    
    def __init__(self, initial_state: Dict[str, Any] = None):
        self._state = initial_state.copy() if initial_state else {}
    
    def get(self, key: str, default: Any = None) -> Any:
        return self._state.get(key, default)
    
    def set(self, key: str, value: Any) -> None:
        self._state[key] = value
    
    def update(self, updates: Dict[str, Any]) -> None:
        self._state.update(updates)
    
    def to_dict(self) -> Dict[str, Any]:
        return deepcopy(self._state)
    
    def copy(self) -> 'WorkflowState':
        return WorkflowState(self._state)

