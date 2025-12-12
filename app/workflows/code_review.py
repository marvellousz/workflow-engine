"""Code Review Mini-Agent workflow tools."""

from app.engine.tools import register_tool
from app.engine.state import WorkflowState
import re
import ast


@register_tool("extract_functions")
def extract_functions(state: WorkflowState) -> dict:
    """Extract function definitions from code."""
    code = state.get("code", "")
    if not code:
        return {"error": "No code provided", "functions": []}
    
    try:
        tree = ast.parse(code)
        functions = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                func_info = {
                    "name": node.name,
                    "line_start": node.lineno,
                    "line_end": node.end_lineno if hasattr(node, 'end_lineno') else node.lineno,
                    "args_count": len(node.args.args),
                    "body_lines": len(node.body) if node.body else 0
                }
                functions.append(func_info)
        
        return {"functions": functions, "function_count": len(functions)}
    except SyntaxError as e:
        return {"error": f"Syntax error: {e}", "functions": []}


@register_tool("check_complexity")
def check_complexity(state: WorkflowState) -> dict:
    """Check cyclomatic complexity of functions."""
    functions = state.get("functions", [])
    if not functions:
        return {"error": "No functions found", "complexity_scores": {}}
    
    code = state.get("code", "")
    complexity_scores = {}
    
    for func in functions:
        func_name = func["name"]
        complexity = func.get("args_count", 0) + func.get("body_lines", 0)
        complexity_scores[func_name] = complexity
    
    avg_complexity = sum(complexity_scores.values()) / len(complexity_scores) if complexity_scores else 0
    
    return {
        "complexity_scores": complexity_scores,
        "average_complexity": avg_complexity,
        "max_complexity": max(complexity_scores.values()) if complexity_scores else 0
    }


@register_tool("detect_issues")
def detect_issues(state: WorkflowState) -> dict:
    """Detect basic code issues."""
    code = state.get("code", "")
    functions = state.get("functions", [])
    complexity_scores = state.get("complexity_scores", {})
    
    issues = []
    
    for func in functions:
        if func.get("body_lines", 0) > 50:
            issues.append({
                "type": "long_function",
                "function": func["name"],
                "message": f"Function '{func['name']}' is too long ({func['body_lines']} lines)"
            })
    
    for func_name, complexity in complexity_scores.items():
        if complexity > 15:
            issues.append({
                "type": "high_complexity",
                "function": func_name,
                "message": f"Function '{func_name}' has high complexity ({complexity})"
            })
    
    if "print(" in code and "logging" not in code:
        issues.append({
            "type": "code_smell",
            "function": None,
            "message": "Code uses print() instead of logging"
        })
    
    for func in functions:
        func_name = func["name"]
        if f"def {func_name}" in code:
            pattern = rf'def {func_name}\([^)]*\):\s*"""[^"]*"""'
            if not re.search(pattern, code, re.MULTILINE):
                issues.append({
                    "type": "missing_docstring",
                    "function": func_name,
                    "message": f"Function '{func_name}' is missing a docstring"
                })
    
    return {
        "issues": issues,
        "issue_count": len(issues)
    }


@register_tool("suggest_improvements")
def suggest_improvements(state: WorkflowState) -> dict:
    """Suggest improvements based on detected issues."""
    issues = state.get("issues", [])
    complexity_scores = state.get("complexity_scores", {})
    
    suggestions = []
    
    for issue in issues:
        if issue["type"] == "long_function":
            suggestions.append({
                "function": issue["function"],
                "suggestion": f"Consider breaking down '{issue['function']}' into smaller functions"
            })
        elif issue["type"] == "high_complexity":
            suggestions.append({
                "function": issue["function"],
                "suggestion": f"Reduce complexity of '{issue['function']}' by extracting helper functions"
            })
        elif issue["type"] == "code_smell":
            suggestions.append({
                "function": None,
                "suggestion": "Replace print() statements with proper logging"
            })
        elif issue["type"] == "missing_docstring":
            suggestions.append({
                "function": issue["function"],
                    "suggestion": f"Add a docstring to '{issue['function']}'"
            })
    
    issue_count = len(issues)
    function_count = state.get("function_count", 1)
    quality_score = max(0, min(1.0, 1.0 - (issue_count / max(function_count * 2, 1))))
    
    return {
        "suggestions": suggestions,
        "quality_score": quality_score,
        "suggestion_count": len(suggestions)
    }


@register_tool("calculate_quality")
def calculate_quality(state: WorkflowState) -> dict:
    """Calculate final quality score."""
    issue_count = state.get("issue_count", 0)
    function_count = state.get("function_count", 1)
    suggestions = state.get("suggestions", [])
    
    quality_score = max(0, min(1.0, 1.0 - (issue_count / max(function_count * 3, 1))))
    
    return {
        "quality_score": quality_score,
        "quality_threshold": state.get("quality_threshold", 0.8)
    }

