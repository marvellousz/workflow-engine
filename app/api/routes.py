"""FastAPI routes for the workflow engine."""

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect, BackgroundTasks
from typing import Dict, Any
import asyncio
import json

from app.models.schemas import (
    CreateGraphRequest, CreateGraphResponse,
    RunGraphRequest, RunGraphResponse,
    StateResponse, ExecutionLogEntry
)
from app.engine.graph import WorkflowGraph, GraphExecutor
from app.engine.storage import graph_storage
import uuid

router = APIRouter()


@router.post("/graph/create", response_model=CreateGraphResponse)
async def create_graph(request: CreateGraphRequest):
    try:
        graph_id = str(uuid.uuid4())
        graph = WorkflowGraph(
            graph_id=graph_id,
            nodes=request.graph.nodes,
            edges=request.graph.edges,
            entry_node=request.graph.entry_node
        )
        graph_storage.create_graph(graph)
        return CreateGraphResponse(graph_id=graph_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/graph/run", response_model=RunGraphResponse)
async def run_graph(request: RunGraphRequest, background_tasks: BackgroundTasks):
    graph = graph_storage.get_graph(request.graph_id)
    if not graph:
        raise HTTPException(status_code=404, detail=f"Graph '{request.graph_id}' not found")
    
    run_id = graph_storage.generate_run_id()
    
    executor = GraphExecutor()
    final_state, execution_log, status = executor.execute(graph, request.initial_state)
    
    graph_storage.store_run(
        run_id=run_id,
        graph_id=request.graph_id,
        initial_state=request.initial_state,
        final_state=final_state,
        execution_log=execution_log,
        status=status
    )
    
    return RunGraphResponse(
        run_id=run_id,
        final_state=final_state,
        execution_log=execution_log,
        status=status
    )


@router.post("/graph/run-async")
async def run_graph_async(request: RunGraphRequest, background_tasks: BackgroundTasks):
    graph = graph_storage.get_graph(request.graph_id)
    if not graph:
        raise HTTPException(status_code=404, detail=f"Graph '{request.graph_id}' not found")
    
    run_id = graph_storage.generate_run_id()
    graph_storage.mark_run_running(run_id, request.graph_id, request.initial_state)
    
    async def execute_workflow():
        executor = GraphExecutor()
        
        def log_callback(log_entry: ExecutionLogEntry):
            graph_storage.update_running_run(run_id, log_entry)
        
        final_state, execution_log, status = await executor.execute_async(
            graph, request.initial_state, log_callback=log_callback
        )
        
        graph_storage.finish_running_run(run_id, final_state, execution_log, status)
    
    background_tasks.add_task(execute_workflow)
    
    return {"run_id": run_id, "status": "running"}


@router.websocket("/graph/stream/{run_id}")
async def stream_workflow_logs(websocket: WebSocket, run_id: str):
    await websocket.accept()
    
    try:
        run = graph_storage.get_running_run(run_id)
        if not run:
            run = graph_storage.get_run(run_id)
            if not run:
                await websocket.send_json({"error": f"Run '{run_id}' not found"})
                await websocket.close()
                return
        
        if run.get("status") == "running":
            last_log_index = 0
            while True:
                current_run = graph_storage.get_running_run(run_id)
                if not current_run:
                    current_run = graph_storage.get_run(run_id)
                    if current_run and current_run["status"] != "running":
                        await websocket.send_json({
                            "type": "completed",
                            "status": current_run["status"],
                            "final_state": current_run["final_state"]
                        })
                        break
                
                if current_run:
                    logs = current_run.get("execution_log", [])
                    if len(logs) > last_log_index:
                        for log_entry in logs[last_log_index:]:
                            if isinstance(log_entry, ExecutionLogEntry):
                                await websocket.send_json({
                                    "type": "log",
                                    "log_entry": {
                                        "node_name": log_entry.node_name,
                                        "timestamp": log_entry.timestamp,
                                        "state_snapshot": log_entry.state_snapshot
                                    }
                                })
                            else:
                                await websocket.send_json({
                                    "type": "log",
                                    "log_entry": log_entry
                                })
                        last_log_index = len(logs)
                
                await asyncio.sleep(0.1)
        else:
            logs = run.get("execution_log", [])
            for log_entry in logs:
                if isinstance(log_entry, ExecutionLogEntry):
                    await websocket.send_json({
                        "type": "log",
                        "log_entry": {
                            "node_name": log_entry.node_name,
                            "timestamp": log_entry.timestamp,
                            "state_snapshot": log_entry.state_snapshot
                        }
                    })
                else:
                    await websocket.send_json({
                        "type": "log",
                        "log_entry": log_entry
                    })
            await websocket.send_json({
                "type": "completed",
                "status": run["status"],
                "final_state": run.get("final_state", {})
            })
    
    except WebSocketDisconnect:
        pass
    except Exception as e:
        await websocket.send_json({"error": str(e)})
        await websocket.close()


@router.get("/graph/state/{run_id}", response_model=StateResponse)
async def get_state(run_id: str):
    run = graph_storage.get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found")
    
    current_node = None
    if run["execution_log"]:
        current_node = run["execution_log"][-1].node_name
    
    return StateResponse(
        run_id=run_id,
        current_state=run["final_state"],
        current_node=current_node,
        status=run["status"]
    )

