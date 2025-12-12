"""Example usage of async execution and WebSocket streaming."""

import requests
import asyncio
import websockets
import json

BASE_URL = "http://localhost:8000/api/v1"


def create_graph():
    """Create a simple workflow graph."""
    graph_def = {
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
    
    response = requests.post(f"{BASE_URL}/graph/create", json=graph_def)
    response.raise_for_status()
    return response.json()["graph_id"]


async def stream_logs(run_id: str):
    """Connect to WebSocket and stream logs."""
    uri = f"ws://localhost:8000/api/v1/graph/stream/{run_id}"
    
    async with websockets.connect(uri) as websocket:
        print(f"Connected to WebSocket for run {run_id}")
        print("Streaming logs...\n")
        
        while True:
            try:
                message = await websocket.recv()
                data = json.loads(message)
                
                if data.get("type") == "log":
                    log_entry = data["log_entry"]
                    print(f"[{log_entry['node_name']}] State: {list(log_entry['state_snapshot'].keys())}")
                
                elif data.get("type") == "completed":
                    print(f"\nWorkflow completed with status: {data['status']}")
                    print(f"Final state keys: {list(data['final_state'].keys())}")
                    break
                
                elif data.get("error"):
                    print(f"Error: {data['error']}")
                    break
            
            except websockets.exceptions.ConnectionClosed:
                print("WebSocket connection closed")
                break


def main():
    """Demonstrate async execution with WebSocket streaming."""
    print("Creating graph...")
    graph_id = create_graph()
    print(f"Graph created: {graph_id}\n")
    
    print("Starting async workflow execution...")
    run_request = {
        "graph_id": graph_id,
        "initial_state": {
            "code": '''
def test_function(x):
    result = 0
    for i in range(x):
        result += i
    return result
''',
            "quality_threshold": 0.8
        }
    }
    
    response = requests.post(f"{BASE_URL}/graph/run-async", json=run_request)
    response.raise_for_status()
    result = response.json()
    run_id = result["run_id"]
    
    print(f"Run started: {run_id}")
    print("Connecting to WebSocket for real-time logs...\n")
    
    asyncio.run(stream_logs(run_id))


if __name__ == "__main__":
    try:
        main()
    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to the API server.")
        print("Make sure the server is running: uvicorn app.main:app --reload")
    except Exception as e:
        print(f"Error: {e}")

