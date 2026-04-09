"""Typed OpenEnv client for Accessible Crisis Communication Hub."""

from __future__ import annotations

from openenv.core.client_types import StepResult
from openenv.core.env_client import EnvClient

from .models import CrisisAction, CrisisObservation, CrisisState


class AccessibleCrisisCommEnv(EnvClient[CrisisAction, CrisisObservation, CrisisState]):
    def _step_payload(self, action: CrisisAction) -> dict:
        return action.model_dump()

    def _parse_result(self, payload: dict) -> StepResult[CrisisObservation]:
        obs_data = payload.get("observation", payload)
        obs = CrisisObservation(**obs_data)
        return StepResult(
            observation=obs,
            reward=payload.get("reward", obs.reward),
            done=payload.get("done", obs.done),
        )

    def _parse_state(self, payload: dict) -> CrisisState:
        return CrisisState(**payload)
