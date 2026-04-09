"""Programmatic graders that produce a final 0.0–1.0 score per task.

Scoring dimensions:
  1. Population coverage  (40%)  — % of groups reached via appropriate channel
  2. Content adaptation   (25%)  — did content match each group's needs?
  3. Timeliness           (20%)  — how early was each group first contacted?
  4. Resource efficiency   (15%)  — correct prioritisation, minimal waste
"""

from __future__ import annotations

from .channels import is_channel_appropriate
from .models import (
    AlertRecord,
    PopulationGroup,
    PopulationGroupID,
    SimplificationLevel,
)


def _coverage_score(
    groups: list[PopulationGroup],
    alerts: list[AlertRecord],
) -> float:
    """Fraction of groups that received at least one appropriate-channel alert."""
    if not groups:
        return 0.0
    valid_group_ids = {g.group_id for g in groups}
    reached = set()
    for alert in alerts:
        if alert.target_group in valid_group_ids and is_channel_appropriate(alert.channel, alert.target_group):
            reached.add(alert.target_group)
    return len(reached) / len(groups)


def _adaptation_score(
    groups: list[PopulationGroup],
    alerts: list[AlertRecord],
) -> float:
    """How well was content adapted per group?  1.0 = perfect adaptation."""
    if not alerts:
        return 0.0

    points = 0.0
    checks = 0

    needs_simple = {PopulationGroupID.COGNITIVE, PopulationGroupID.ELDERLY}
    needs_lang = {
        PopulationGroupID.NON_ENGLISH_ES: "es",
        PopulationGroupID.NON_ENGLISH_ZH: "zh",
    }

    group_ids = {g.group_id for g in groups}

    for gid in group_ids:
        group_alerts = [a for a in alerts if a.target_group == gid]
        if not group_alerts:
            continue

        if gid in needs_simple:
            checks += 1
            simplified = any(
                a.simplification_level
                in (SimplificationLevel.SIMPLIFIED, SimplificationLevel.VERY_SIMPLIFIED)
                for a in group_alerts
            )
            if simplified:
                points += 1.0

        if gid in needs_lang:
            checks += 1
            expected = needs_lang[gid]
            translated = any(a.language == expected for a in group_alerts)
            if translated:
                points += 1.0

        # Content length check — every group should get meaningful content
        checks += 1
        has_content = any(len(a.content.strip()) >= 20 for a in group_alerts)
        if has_content:
            points += 1.0

    return points / max(checks, 1)


def _timeliness_score(
    groups: list[PopulationGroup],
    alerts: list[AlertRecord],
    max_steps: int,
) -> float:
    """Earlier contact → higher score. Normalized per group."""
    if not groups or not alerts:
        return 0.0

    group_ids = {g.group_id for g in groups}
    total = 0.0

    for gid in group_ids:
        group_alerts = [a for a in alerts if a.target_group == gid]
        if group_alerts:
            first_step = min(a.step for a in group_alerts)
            total += 1.0 - (first_step / max(max_steps, 1))
        # else: 0 contribution — group never reached

    return total / len(group_ids)


def _efficiency_score(
    alerts: list[AlertRecord],
    evac_dispatched_to: set[PopulationGroupID],
    mobility_groups: set[PopulationGroupID],
) -> float:
    """Reward correct prioritization, penalize duplicates and waste."""
    if not alerts:
        return 0.0

    score = 1.0

    # Penalize duplicates (same group + channel)
    seen: set[tuple[PopulationGroupID, str]] = set()
    duplicates = 0
    for a in alerts:
        key = (a.target_group, a.channel.value)
        if key in seen:
            duplicates += 1
        seen.add(key)

    dup_penalty = min(duplicates * 0.05, 0.3)
    score -= dup_penalty

    # Reward dispatching evacuation to mobility groups
    if mobility_groups:
        dispatched_frac = len(evac_dispatched_to & mobility_groups) / len(mobility_groups)
        score = score * 0.7 + dispatched_frac * 0.3

    # Penalize inappropriate channel usage
    inappropriate_count = sum(1 for a in alerts if not a.was_appropriate)
    inapp_penalty = min(inappropriate_count * 0.08, 0.4)
    score -= inapp_penalty

    return max(score, 0.0)


def grade_episode(
    groups: list[PopulationGroup],
    alerts: list[AlertRecord],
    max_steps: int,
    evac_dispatched_to: set[PopulationGroupID],
) -> dict:
    """Compute final grade. Returns dict with component scores and total."""
    mobility_groups = {
        g.group_id
        for g in groups
        if g.group_id in (PopulationGroupID.MOBILITY_IMPAIRED, PopulationGroupID.ELDERLY)
    }

    cov = _coverage_score(groups, alerts)
    ada = _adaptation_score(groups, alerts)
    tim = _timeliness_score(groups, alerts, max_steps)
    eff = _efficiency_score(alerts, evac_dispatched_to, mobility_groups)

    total = round(0.40 * cov + 0.25 * ada + 0.20 * tim + 0.15 * eff, 4)

    return {
        "coverage": round(cov, 4),
        "adaptation": round(ada, 4),
        "timeliness": round(tim, 4),
        "efficiency": round(eff, 4),
        "total": min(total, 1.0),
        "weights": {
            "coverage": 0.40,
            "adaptation": 0.25,
            "timeliness": 0.20,
            "efficiency": 0.15,
        },
    }
