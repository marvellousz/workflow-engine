"""Tool registry for workflow nodes."""

from typing import Any, Callable, Dict
import functools


class ToolRegistry:
    """Registry for tools (Python functions) that nodes can call."""
    
    def __init__(self):
        self._tools: Dict[str, Callable] = {}
    
    def register(self, name: str, func: Callable) -> None:
        if not callable(func):
            raise ValueError(f"Tool '{name}' must be callable")
        self._tools[name] = func
    
    def get(self, name: str) -> Callable:
        if name not in self._tools:
            raise KeyError(f"Tool '{name}' not found in registry")
        return self._tools[name]
    
    def has(self, name: str) -> bool:
        return name in self._tools
    
    def list_tools(self) -> list[str]:
        return list(self._tools.keys())


# Global tool registry instance
tool_registry = ToolRegistry()


def register_tool(name: str = None):
    def decorator(func: Callable):
        tool_name = name or func.__name__
        tool_registry.register(tool_name, func)
        return func
    return decorator

