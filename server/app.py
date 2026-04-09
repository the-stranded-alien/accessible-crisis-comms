"""FastAPI server for the Accessible Crisis Communication Hub.

Endpoints:
  POST /reset       — start a new episode
  POST /step        — execute one action
  GET  /state       — current episode metadata
  GET  /tasks       — list available tasks
  GET  /health      — health check
  GET  /docs        — auto-generated API docs (FastAPI default)
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn

from .environment import CrisisCommEnvironment
from .models import CrisisAction, CrisisObservation, CrisisState
from .tasks import TASK_REGISTRY

app = FastAPI(
    title="Accessible Crisis Communication Hub",
    description=(
        "An OpenEnv-compliant RL environment where AI agents must dispatch "
        "accessible emergency alerts to diverse populations including persons "
        "with disabilities during unfolding crises."
    ),
    version="1.0.0",
)

env = CrisisCommEnvironment()


# ── Request / Response models ─────────────────────────────────────────────

class ResetRequest(BaseModel):
    task_id: Optional[str] = None
    seed: Optional[int] = None
    episode_id: Optional[str] = None


class TaskInfo(BaseModel):
    task_id: str
    name: str
    difficulty: str
    description: str
    max_steps: int


class TaskListResponse(BaseModel):
    tasks: List[TaskInfo]


class HealthResponse(BaseModel):
    status: str
    environment: str
    version: str


# ── Endpoints ─────────────────────────────────────────────────────────────

@app.post("/reset", response_model=CrisisObservation)
def reset(req: ResetRequest = ResetRequest()) -> CrisisObservation:
    try:
        obs = env.reset(
            task_id=req.task_id,
            seed=req.seed,
            episode_id=req.episode_id,
        )
        return obs
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/step", response_model=CrisisObservation)
def step(action: CrisisAction) -> CrisisObservation:
    try:
        obs = env.step(action)
        return obs
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/state", response_model=CrisisState)
def get_state() -> CrisisState:
    return env.state


@app.get("/tasks", response_model=TaskListResponse)
def get_tasks() -> TaskListResponse:
    tasks = [
        TaskInfo(
            task_id=t.task_id,
            name=t.name,
            difficulty=t.difficulty,
            description=t.description,
            max_steps=t.max_steps,
        )
        for t in TASK_REGISTRY.values()
    ]
    return TaskListResponse(tasks=tasks)


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(
        status="healthy",
        environment="accessible-crisis-comms",
        version="1.0.0",
    )


def main() -> None:
    """Console entrypoint for `uv run server` or installed script `server`."""
    uvicorn.run("server.app:app", host="0.0.0.0", port=7860)


if __name__ == "__main__":
    main()
