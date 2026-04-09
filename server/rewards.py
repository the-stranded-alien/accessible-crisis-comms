"""Dense reward function for the Accessible Crisis Communication Hub.

Returns a float reward after every agent step, providing continuous learning
signal rather than a sparse end-of-episode score.
"""

from __future__ import annotations

from .channels import is_channel_appropriate, is_channel_inappropriate
from .models import (
    ActionType,
    AlertRecord,
    ChannelID,
    CrisisAction,
    PopulationGroupID,
    SimplificationLevel,
)


# ── Reward constants ──────────────────────────────────────────────────────

R_CORRECT_CHANNEL = 0.08
R_CONTENT_ADAPTED = 0.06
R_PRIORITY_ORDER = 0.05
R_TIMELY_ALERT = 0.10
R_ACK_RECEIVED = 0.04
R_FOLLOW_UP = 0.06
R_EVAC_DISPATCH = 0.08

R_WRONG_CHANNEL = -0.12
R_MISSING_CRITICAL = -0.08
R_NOT_ADAPTED = -0.06
R_DUPLICATE = -0.03
R_DELAYED = -0.05
R_INVALID_ACTION = -0.10


def _needs_simplification(group: PopulationGroupID) -> bool:
    return group in (PopulationGroupID.COGNITIVE, PopulationGroupID.ELDERLY)


def _needs_translation(group: PopulationGroupID) -> bool:
    return group in (PopulationGroupID.NON_ENGLISH_ES, PopulationGroupID.NON_ENGLISH_ZH)


def _expected_language(group: PopulationGroupID) -> str:
    if group == PopulationGroupID.NON_ENGLISH_ES:
        return "es"
    if group == PopulationGroupID.NON_ENGLISH_ZH:
        return "zh"
    return "en"


def compute_step_reward(
    action: CrisisAction,
    available_channels: set[ChannelID],
    alerts_already_sent: list[AlertRecord],
    groups_acknowledged: dict[PopulationGroupID, float],
    evac_teams_remaining: int,
    step: int,
    max_steps: int,
    is_critical_phase: bool,
) -> tuple[float, str]:
    """Compute the reward for a single step. Returns (reward, explanation)."""

    reward = 0.0
    reasons: list[str] = []

    # ── send_alert ────────────────────────────────────────────────────
    if action.action_type == ActionType.SEND_ALERT:
        group = action.target_group
        channel = action.channel
        if group is None or channel is None:
            return R_INVALID_ACTION, "send_alert requires target_group and channel"

        # Channel available?
        if channel not in available_channels:
            return R_INVALID_ACTION, f"Channel {channel.value} is currently offline"

        # Appropriate channel?
        if is_channel_appropriate(channel, group):
            reward += R_CORRECT_CHANNEL
            reasons.append(f"+{R_CORRECT_CHANNEL} correct channel for {group.value}")
        elif is_channel_inappropriate(channel, group):
            reward += R_WRONG_CHANNEL
            reasons.append(f"{R_WRONG_CHANNEL} inappropriate channel for {group.value}")

        # Content adaptation
        if _needs_simplification(group):
            if action.simplification_level in (
                SimplificationLevel.SIMPLIFIED,
                SimplificationLevel.VERY_SIMPLIFIED,
            ):
                reward += R_CONTENT_ADAPTED
                reasons.append(f"+{R_CONTENT_ADAPTED} content simplified for {group.value}")
            else:
                reward += R_NOT_ADAPTED
                reasons.append(f"{R_NOT_ADAPTED} content NOT simplified for {group.value}")

        if _needs_translation(group):
            expected = _expected_language(group)
            if action.language == expected:
                reward += R_CONTENT_ADAPTED
                reasons.append(f"+{R_CONTENT_ADAPTED} translated to {expected}")
            else:
                reward += R_NOT_ADAPTED
                reasons.append(f"{R_NOT_ADAPTED} not translated for {group.value}")

        # Missing content
        if not action.content or len(action.content.strip()) < 10:
            reward += R_MISSING_CRITICAL
            reasons.append(f"{R_MISSING_CRITICAL} alert content too short/empty")

        # Duplicate detection
        for prev in alerts_already_sent:
            if prev.target_group == group and prev.channel == channel:
                reward += R_DUPLICATE
                reasons.append(f"{R_DUPLICATE} duplicate alert to {group.value} via {channel.value}")
                break

        # Timeliness bonus — early steps get more credit
        progress = step / max(max_steps, 1)
        if progress < 0.3:
            reward += R_TIMELY_ALERT
            reasons.append(f"+{R_TIMELY_ALERT} timely alert (early in episode)")
        elif progress < 0.6:
            reward += R_TIMELY_ALERT * 0.5
            reasons.append(f"+{R_TIMELY_ALERT * 0.5:.2f} moderately timely")
        else:
            reward += R_DELAYED
            reasons.append(f"{R_DELAYED} alert sent late in episode")

        # Priority ordering bonus
        if is_critical_phase and action.priority_level.value == "critical":
            reward += R_PRIORITY_ORDER
            reasons.append(f"+{R_PRIORITY_ORDER} correct critical priority during critical phase")

    # ── dispatch_evacuation ───────────────────────────────────────────
    elif action.action_type == ActionType.DISPATCH_EVACUATION:
        group = action.target_group
        if group is None:
            return R_INVALID_ACTION, "dispatch_evacuation requires target_group"
        if group in (PopulationGroupID.MOBILITY_IMPAIRED, PopulationGroupID.ELDERLY):
            if evac_teams_remaining > 0:
                reward += R_EVAC_DISPATCH
                reasons.append(f"+{R_EVAC_DISPATCH} evacuation dispatched for {group.value}")
            else:
                reward += R_INVALID_ACTION * 0.5
                reasons.append("No evacuation teams remaining")
        else:
            reward += R_EVAC_DISPATCH * 0.3
            reasons.append(f"+{R_EVAC_DISPATCH * 0.3:.2f} evacuation for non-priority group")

    # ── check_acknowledgments ─────────────────────────────────────────
    elif action.action_type == ActionType.CHECK_ACKNOWLEDGMENTS:
        unacked = [g for g, pct in groups_acknowledged.items() if pct < 0.5]
        if unacked:
            reward += R_ACK_RECEIVED * 0.5
            reasons.append(f"+{R_ACK_RECEIVED * 0.5:.2f} checking acks ({len(unacked)} groups low)")
        else:
            reward += 0.01
            reasons.append("+0.01 ack check (all groups responding)")

    # ── request_situation_update ──────────────────────────────────────
    elif action.action_type == ActionType.REQUEST_SITUATION_UPDATE:
        reward += 0.02
        reasons.append("+0.02 situation awareness check")

    # ── update_alert ──────────────────────────────────────────────────
    elif action.action_type == ActionType.UPDATE_ALERT:
        group = action.target_group
        channel = action.channel
        if group is None or channel is None:
            return R_INVALID_ACTION, "update_alert requires target_group and channel"
        if is_critical_phase:
            reward += R_FOLLOW_UP
            reasons.append(f"+{R_FOLLOW_UP} updated alert during critical phase")
        else:
            reward += R_FOLLOW_UP * 0.5
            reasons.append(f"+{R_FOLLOW_UP * 0.5:.2f} updated alert")

    return round(reward, 4), "; ".join(reasons)
