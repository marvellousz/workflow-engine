"""Example usage of the workflow engine API."""

import requests
import json

BASE_URL = "http://localhost:8000/api/v1"


def create_code_review_graph():
    graph_definition = {
        "graph": {
            "nodes": [
                {"name": "extract", "function": "extract_functions"},
                {"name": "complexity", "function": "check_complexity"},
                {"name": "detect", "function": "detect_issues"},
                {"name": "suggest", "function": "suggest_improvements"},
                {"name": "quality", "function": "calculate_quality"}
            ],
            "edges": [
                {"from_node": "extract", "to_node": "complexity"},
                {"from_node": "complexity", "to_node": "detect"},
                {"from_node": "detect", "to_node": "suggest"},
                {"from_node": "suggest", "to_node": "quality"},
                {
                    "from_node": "quality",
                    "to_node": "detect",
                    "condition": "quality_score < quality_threshold"
                }
            ],
            "entry_node": "extract"
        }
    }
    
    response = requests.post(f"{BASE_URL}/graph/create", json=graph_definition)
    response.raise_for_status()
    graph_id = response.json()["graph_id"]
    print(f"Created graph with ID: {graph_id}")
    return graph_id


def run_code_review(graph_id: str, code: str, quality_threshold: float = 0.8):
    run_request = {
        "graph_id": graph_id,
        "initial_state": {
            "code": code,
            "quality_threshold": quality_threshold
        }
    }
    
    response = requests.post(f"{BASE_URL}/graph/run", json=run_request)
    response.raise_for_status()
    result = response.json()
    
    print(f"\nRun ID: {result['run_id']}")
    print(f"Status: {result['status']}")
    
    if result['final_state'].get('warning'):
        print(f"Warning: {result['final_state']['warning']}")
    if result['final_state'].get('error'):
        print(f"Error: {result['final_state']['error']}")
    
    print(f"\nExecution Summary:")
    print(f"  Nodes executed: {len(result['execution_log'])}")
    print(f"  Functions found: {result['final_state'].get('function_count', 0)}")
    print(f"  Issues detected: {result['final_state'].get('issue_count', 0)}")
    print(f"  Quality score: {result['final_state'].get('quality_score', 0):.2f}")
    print(f"  Quality threshold: {result['final_state'].get('quality_threshold', 0):.2f}")
    
    if result['final_state'].get('issues'):
        print(f"\nIssues Found:")
        for issue in result['final_state']['issues']:
            print(f"  - {issue['message']}")
    
    if result['final_state'].get('suggestions'):
        print(f"\nSuggestions:")
        for suggestion in result['final_state']['suggestions']:
            print(f"  - {suggestion['suggestion']}")
    
    return result


if __name__ == "__main__":
    # Example code to review
    code_to_review = '''
def complex_function(x, y, z):
    result = 0
    for i in range(x):
        for j in range(y):
            for k in range(z):
                result += i * j * k
                print(f"Processing {i}, {j}, {k}")
    return result

def another_function(a, b):
    return a + b

def yet_another_function(data):
    processed = []
    for item in data:
        if item > 10:
            processed.append(item * 2)
        else:
            processed.append(item)
    return processed
'''
    
    try:
        # Create graph
        graph_id = create_code_review_graph()
        
        # Run code review
        result = run_code_review(graph_id, code_to_review, quality_threshold=0.7)
        
        # Get state
        run_id = result['run_id']
        state_response = requests.get(f"{BASE_URL}/graph/state/{run_id}")
        state_response.raise_for_status()
        state = state_response.json()
        print(f"\nCurrent State (via GET /graph/state/{run_id}):")
        print(f"  Status: {state['status']}")
        print(f"  Current Node: {state.get('current_node', 'N/A')}")
        
    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to the API server.")
        print("Make sure the server is running: uvicorn app.main:app --reload")
    except Exception as e:
        print(f"Error: {e}")

