"""Condition evaluation for branching and looping."""

from typing import Any, Dict


def evaluate_condition(condition: str, state: Dict[str, Any]) -> bool:
    """
    Evaluate a condition expression against the state.
    
    Supports simple Python expressions like:
    - "quality_score >= 0.8"
    - "len(issues) > 0"
    - "status == 'completed'"
    
    Args:
        condition: String expression to evaluate
        state: Current workflow state dictionary
        
    Returns:
        Boolean result of the condition evaluation
    """
    if not condition:
        return True
    
    try:
        safe_dict = {
            '__builtins__': {
                'len': len,
                'str': str,
                'int': int,
                'float': float,
                'bool': bool,
                'max': max,
                'min': min,
                'sum': sum,
            }
        }
        safe_dict.update(state)
        result = eval(condition, safe_dict, {})
        return bool(result)
    except Exception as e:
        print(f"Error evaluating condition '{condition}': {e}")
        return False

