"""Task definitions for the Accessible Crisis Communication Hub."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class TaskDef:
    task_id: str
    name: str
    difficulty: str
    description: str
    scenario_id: str
    max_steps: int
    success_criteria: dict[str, float] = field(default_factory=dict)


TASK_REGISTRY: dict[str, TaskDef] = {
    "task_easy_fire": TaskDef(
        task_id="task_easy_fire",
        name="Office Fire Alert",
        difficulty="easy",
        description=(
            "A fire alarm has been triggered in a small office building. "
            "4 population groups are present (general, deaf/HoH, blind, "
            "mobility-impaired). All channels are operational. "
            "Send appropriate alerts and dispatch evacuation assistance."
        ),
        scenario_id="easy_fire",
        max_steps=15,
        success_criteria={
            "min_population_coverage": 0.80,
            "min_channel_appropriateness": 0.75,
            "min_content_adaptation": 0.60,
        },
    ),
    "task_medium_earthquake": TaskDef(
        task_id="task_medium_earthquake",
        name="Campus Earthquake Response",
        difficulty="medium",
        description=(
            "A magnitude 5.8 earthquake has struck a university campus. "
            "6 population groups across multiple buildings. "
            "Aftershock will disable some channels mid-episode. "
            "Manage evolving situation updates and follow up on non-responders."
        ),
        scenario_id="medium_earthquake",
        max_steps=30,
        success_criteria={
            "min_population_coverage": 0.85,
            "min_channel_appropriateness": 0.80,
            "min_content_adaptation": 0.70,
            "min_timeliness": 0.65,
        },
    ),
    "task_hard_chemical": TaskDef(
        task_id="task_hard_chemical",
        name="Hospital Chemical Cascade",
        difficulty="hard",
        description=(
            "Hazardous chemical spill in a hospital complex with cascading "
            "failures: power outage, wind shift changes directives, limited "
            "evacuation teams. 8 population groups including patients. "
            "Channels degrade progressively. Must adapt in real time."
        ),
        scenario_id="hard_chemical",
        max_steps=45,
        success_criteria={
            "min_population_coverage": 0.90,
            "min_channel_appropriateness": 0.85,
            "min_content_adaptation": 0.75,
            "min_timeliness": 0.70,
            "min_resource_efficiency": 0.60,
        },
    ),
    "task_expert_multisite": TaskDef(
        task_id="task_expert_multisite",
        name="Dual-Site Coordinated Crisis",
        difficulty="expert",
        description=(
            "Two simultaneous emergencies: tornado warning at a school and "
            "gas leak at a community center. Shared evacuation resources. "
            "9 population sub-groups across 2 sites. Channels degrade when "
            "tornado hits. Must coordinate response across both locations."
        ),
        scenario_id="expert_multisite",
        max_steps=60,
        success_criteria={
            "min_population_coverage": 0.90,
            "min_channel_appropriateness": 0.85,
            "min_content_adaptation": 0.80,
            "min_timeliness": 0.70,
            "min_resource_efficiency": 0.65,
        },
    ),
}
