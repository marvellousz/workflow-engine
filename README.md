# Workflow Engine

A minimal workflow/graph engine for building agent workflows. Supports nodes, edges, branching, looping, and a tool registry system.

## How to Run

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start server
uvicorn app.main:app --reload

# In another terminal, run demo
python demo.py
```

API available at `http://localhost:8000`, docs at `http://localhost:8000/docs`.

## Example Scripts

- **`demo.py`** - Basic synchronous example. Uses `POST /graph/run` to execute workflows and shows results after completion. Good for quick testing and understanding the API.

- **`stream.py`** - Async execution with WebSocket streaming. Uses `POST /graph/run-async` for non-blocking execution and `WS /graph/stream/{run_id}` for real-time log streaming. Demonstrates optional features for long-running workflows.

## What the Workflow Engine Supports

- **Nodes**: Python functions that read and modify shared state
- **State**: Dictionary-based state that flows between nodes
- **Edges**: Define execution order with optional conditions
- **Branching**: Conditional routing based on state values
- **Looping**: Run nodes repeatedly until conditions are met
- **Tool Registry**: Centralized registry of reusable Python functions

## API Endpoints

- `POST /api/v1/graph/create` - Create a workflow graph
- `POST /api/v1/graph/run` - Execute a workflow graph
- `GET /api/v1/graph/state/{run_id}` - Get workflow state

## Example Workflow

The codebase includes a Code Review Mini-Agent workflow (`app/workflows/code_review.py`) as the sample workflow to demonstrate the engine capabilities:

1. Extract functions from code
2. Check complexity
3. Detect issues
4. Suggest improvements
5. Loop until quality threshold is met

Run `demo.py` or `stream.py` to see this workflow in action.

## What Would I Improve With More Time

1. Replace `eval()` with a proper expression parser for security
2. Add database persistence (PostgreSQL/SQLite)
3. Enhanced error handling and retry mechanisms
4. Pre-execution graph validation (cycle detection, function existence checks)
5. Parallel node execution support
6. State versioning for debugging
