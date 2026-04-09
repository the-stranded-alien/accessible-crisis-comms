"""Core Environment for the Accessible Crisis Communication Hub.

Implements the OpenEnv reset() / step() / state contract.
"""

from __future__ import annotations

import random
import uuid
from typing import Optional

from .channels import get_operational_channels, is_channel_appropriate, is_channel_inappropriate
from .graders import grade_episode
from .models import (
    ActionType,
    AlertRecord,
    ChannelID,
    CrisisAction,
    CrisisObservation,
    CrisisState,
    PopulationGroupID,
    Severity,
    SituationPhase,
)
from .populations import make_group
from .rewards import compute_step_reward
from .scenarios import SCENARIO_REGISTRY, Scenario
from .tasks import TASK_REGISTRY, TaskDef


class CrisisCommEnvironment:
    """OpenEnv-style environment — one instance per episode."""

    SECONDS_PER_STEP = 30  # simulated real-time seconds per agent step

    def __init__(self) -> None:
        self._state = CrisisState()
        self._task: Optional[TaskDef] = None
        self._scenario: Optional[Scenario] = None
        self._alerts: list[AlertRecord] = []
        self._disabled_channels: set[ChannelID] = set()
        self._current_severity: Severity = Severity.LOW
        self._current_situation: str = ""
        self._groups: list = []
        self._group_ack: dict[PopulationGroupID, float] = {}
        self._evac_teams: int = 0
        self._evac_dispatched_to: set[PopulationGroupID] = set()
        self._active_phases: list[SituationPhase] = []
        self._done = False
        self._cumulative_reward = 0.0
        self._grade: Optional[dict] = None

    # ── reset ─────────────────────────────────────────────────────────

    def reset(
        self,
        task_id: Optional[str] = None,
        seed: Optional[int] = None,
        episode_id: Optional[str] = None,
        **kwargs,
    ) -> CrisisObservation:
        if seed is not None:
            random.seed(seed)

        if task_id is None:
            task_id = "task_easy_fire"
        task = TASK_REGISTRY.get(task_id)
        if task is None:
            raise ValueError(f"Unknown task_id: {task_id}. Available: {list(TASK_REGISTRY)}")

        scenario = SCENARIO_REGISTRY[task.scenario_id]

        self._task = task
        self._scenario = scenario
        self._alerts = []
        self._disabled_channels = set(scenario.initial_disabled_channels)
        self._current_severity = scenario.initial_severity
        self._current_situation = scenario.initial_situation
        self._evac_teams = scenario.evacuation_teams
        self._evac_dispatched_to = set()
        self._active_phases = list(scenario.phases)
        self._done = False
        self._cumulative_reward = 0.0
        self._grade = None

        self._groups = [
            make_group(ps.group_id, ps.count, ps.location)
            for ps in scenario.populations
        ]
        self._group_ack = {g.group_id: 0.0 for g in self._groups}

        self._state = CrisisState(
            episode_id=episode_id or str(uuid.uuid4()),
            step_count=0,
            task_id=task_id,
            emergency_type=scenario.emergency_type.value,
            total_alerts_sent=0,
            groups_reached=0,
            total_groups=len(self._groups),
            current_severity=self._current_severity.value,
        )

        return self._build_observation(reward=None, message="Episode started. Assess the situation and begin dispatching alerts.")

    # ── step ──────────────────────────────────────────────────────────

    def step(self, action: CrisisAction, **kwargs) -> CrisisObservation:
        if self._done:
            return self._build_observation(reward=0.0, message="Episode already finished.")

        self._state.step_count += 1
        step = self._state.step_count

        # Apply scenario phases
        phase_msg = self._apply_phases(step)

        available = set(get_operational_channels(self._disabled_channels))

        reward, explanation = compute_step_reward(
            action=action,
            available_channels=available,
            alerts_already_sent=self._alerts,
            groups_acknowledged=self._group_ack,
            evac_teams_remaining=self._evac_teams,
            step=step,
            max_steps=self._task.max_steps,
            is_critical_phase=self._current_severity == Severity.CRITICAL,
        )

        # Process the action's side effects
        action_msg = self._process_action(action, available)

        self._cumulative_reward += reward

        # Check termination
        if step >= self._task.max_steps:
            self._done = True

        # If done, compute grade
        if self._done:
            self._grade = grade_episode(
                groups=self._groups,
                alerts=self._alerts,
                max_steps=self._task.max_steps,
                evac_dispatched_to=self._evac_dispatched_to,
            )

        # Update state summary
        reached = len({
            a.target_group for a in self._alerts
            if is_channel_appropriate(a.channel, a.target_group)
        })
        self._state.total_alerts_sent = len(self._alerts)
        self._state.groups_reached = reached
        self._state.current_severity = self._current_severity.value

        parts = [explanation]
        if phase_msg:
            parts.insert(0, f"SITUATION UPDATE: {phase_msg}")
        if action_msg:
            parts.append(action_msg)
        if self._done and self._grade:
            parts.append(f"EPISODE COMPLETE — Final score: {self._grade['total']:.2f}")
        message = " | ".join(parts)

        return self._build_observation(reward=reward, message=message)

    # ── state ─────────────────────────────────────────────────────────

    @property
    def state(self) -> CrisisState:
        return self._state

    # ── internals ─────────────────────────────────────────────────────

    def _build_observation(self, reward: Optional[float], message: str) -> CrisisObservation:
        available = get_operational_channels(self._disabled_channels)
        return CrisisObservation(
            done=self._done,
            reward=reward,
            emergency_type=self._scenario.emergency_type if self._scenario else "fire",
            severity=self._current_severity,
            location=self._scenario.location if self._scenario else "",
            situation_update=self._current_situation,
            affected_populations=self._groups,
            available_channels=available,
            acknowledgments={g.value: pct for g, pct in self._group_ack.items()},
            time_elapsed_seconds=self._state.step_count * self.SECONDS_PER_STEP,
            resources_available={"evacuation_teams": self._evac_teams},
            alerts_sent=self._alerts[-10:],  # last 10 for brevity
            step_count=self._state.step_count,
            max_steps=self._task.max_steps if self._task else 30,
            message=message,
            metadata={
                "cumulative_reward": round(self._cumulative_reward, 4),
                "grade": self._grade,
            },
        )

    def _apply_phases(self, step: int) -> str:
        """Apply any scenario phases triggered at this step."""
        triggered_msgs = []
        remaining = []
        for phase in self._active_phases:
            if step >= phase.triggers_at_step:
                if phase.channels_disabled:
                    self._disabled_channels = set(phase.channels_disabled)
                if phase.new_severity:
                    self._current_severity = phase.new_severity
                if phase.extra_info:
                    self._current_situation = phase.extra_info
                msg = phase.description
                if phase.directive_change:
                    msg += f" NEW DIRECTIVE: {phase.directive_change}"
                triggered_msgs.append(msg)
            else:
                remaining.append(phase)
        self._active_phases = remaining
        return " // ".join(triggered_msgs)

    def _process_action(self, action: CrisisAction, available: set[ChannelID]) -> str:
        """Record side effects of the action and return feedback."""
        if action.action_type == ActionType.SEND_ALERT:
            if action.target_group and action.channel:
                if action.channel in available:
                    appropriate = is_channel_appropriate(action.channel, action.target_group)
                    record = AlertRecord(
                        step=self._state.step_count,
                        target_group=action.target_group,
                        channel=action.channel,
                        content=action.content or "",
                        priority_level=action.priority_level,
                        language=action.language,
                        simplification_level=action.simplification_level,
                        was_appropriate=appropriate,
                    )
                    self._alerts.append(record)
                    self._simulate_ack(action.target_group, appropriate)
                    return f"Alert sent to {action.target_group.value} via {action.channel.value}"
                return f"Channel {action.channel.value} is offline"
            return "send_alert requires target_group and channel"

        elif action.action_type == ActionType.DISPATCH_EVACUATION:
            if action.target_group and self._evac_teams > 0:
                self._evac_teams -= 1
                self._evac_dispatched_to.add(action.target_group)
                return f"Evacuation team dispatched to {action.target_group.value} ({self._evac_teams} remaining)"
            elif self._evac_teams <= 0:
                return "No evacuation teams available"
            return "dispatch_evacuation requires target_group"

        elif action.action_type == ActionType.CHECK_ACKNOWLEDGMENTS:
            low = [g.value for g, pct in self._group_ack.items() if pct < 0.5]
            if low:
                return f"Low acknowledgment from: {', '.join(low)}"
            return "All groups showing adequate acknowledgment"

        elif action.action_type == ActionType.REQUEST_SITUATION_UPDATE:
            return f"Current situation: {self._current_situation}"

        elif action.action_type == ActionType.UPDATE_ALERT:
            if action.target_group and action.channel and action.channel in available:
                appropriate = is_channel_appropriate(action.channel, action.target_group)
                record = AlertRecord(
                    step=self._state.step_count,
                    target_group=action.target_group,
                    channel=action.channel,
                    content=action.content or "",
                    priority_level=action.priority_level,
                    language=action.language,
                    simplification_level=action.simplification_level,
                    was_appropriate=appropriate,
                )
                self._alerts.append(record)
                self._simulate_ack(action.target_group, appropriate)
                return f"Updated alert for {action.target_group.value}"
            return "update_alert requires target_group and a working channel"

        return "Unknown action"

    def _simulate_ack(self, group: PopulationGroupID, appropriate: bool) -> None:
        """Probabilistically simulate acknowledgment from the population."""
        current = self._group_ack.get(group, 0.0)
        if appropriate:
            bump = random.uniform(0.15, 0.35)
        else:
            bump = random.uniform(0.0, 0.05)
        self._group_ack[group] = min(current + bump, 1.0)

    def get_grade(self) -> Optional[dict]:
        return self._grade
