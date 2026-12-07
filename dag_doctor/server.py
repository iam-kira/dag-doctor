"""dag-doctor — an MCP server that triages data-pipeline (Airflow-style) task failures.

Exposes tools an agent (any MCP client) can call to inspect failed runs and get a
diagnosis + suggested fix. Ships sample data (data/sample_runs.json), so it runs with
no Airflow and no API key. Point DAG_DOCTOR_DATA at your own export (same shape) for real runs.

    python -m dag_doctor.server      # stdio MCP server
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from .triage import diagnose

DATA_PATH = Path(
    os.environ.get("DAG_DOCTOR_DATA", Path(__file__).parent.parent / "data" / "sample_runs.json")
)

mcp = FastMCP("dag-doctor")


def _load_runs() -> list[dict]:
    return json.loads(DATA_PATH.read_text(encoding="utf-8"))["runs"]


def _find_task(dag_id: str, run_id: str, task_id: str) -> dict | None:
    for run in _load_runs():
        if run["dag_id"] == dag_id and run["run_id"] == run_id:
            for task in run["tasks"]:
                if task["task_id"] == task_id:
                    return task
    return None


@mcp.tool()
def list_failed_tasks() -> list[dict]:
    """List every failed task across known DAG runs, as {dag_id, run_id, task_id}."""
    failed = []
    for run in _load_runs():
        for task in run["tasks"]:
            if task["state"] == "failed":
                failed.append({"dag_id": run["dag_id"], "run_id": run["run_id"], "task_id": task["task_id"]})
    return failed


@mcp.tool()
def get_task_log(dag_id: str, run_id: str, task_id: str) -> str:
    """Return the raw log for one task instance."""
    task = _find_task(dag_id, run_id, task_id)
    if task is None:
        return f"no such task: {dag_id}/{run_id}/{task_id}"
    return task.get("log", "")


@mcp.tool()
def diagnose_task(dag_id: str, run_id: str, task_id: str) -> dict:
    """Diagnose a failed task: {category, confidence, suggested_fix, evidence}."""
    task = _find_task(dag_id, run_id, task_id)
    if task is None:
        return {"error": f"no such task: {dag_id}/{run_id}/{task_id}"}
    return diagnose(task.get("log", "")).to_dict()


if __name__ == "__main__":
    mcp.run()
