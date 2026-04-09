"""Emergency scenario definitions — the data that drives each task.

Each scenario contains the initial situation, affected populations,
available resources, and optional evolving phases (channel degradation,
aftershocks, cascading failures).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .models import (
    ChannelID,
    EmergencyType,
    PopulationGroupID,
    Severity,
    SituationPhase,
)


@dataclass
class ScenarioPopSpec:
    group_id: PopulationGroupID
    count: int
    location: str = "Zone A"


@dataclass
class Scenario:
    scenario_id: str
    emergency_type: EmergencyType
    initial_severity: Severity
    location: str
    initial_situation: str
    populations: list[ScenarioPopSpec]
    initial_disabled_channels: list[ChannelID] = field(default_factory=list)
    evacuation_teams: int = 2
    phases: list[SituationPhase] = field(default_factory=list)


# ── Task 1: Easy — Small Office Fire ──────────────────────────────────────

SCENARIO_EASY_FIRE = Scenario(
    scenario_id="easy_fire",
    emergency_type=EmergencyType.FIRE,
    initial_severity=Severity.MODERATE,
    location="Building A — 3rd Floor Office",
    initial_situation=(
        "Fire alarm triggered on the 3rd floor of Building A. "
        "Smoke detected in the east wing kitchen area. "
        "All building occupants must be alerted and evacuated. "
        "All communication channels are operational."
    ),
    populations=[
        ScenarioPopSpec(PopulationGroupID.GENERAL, 8, "3rd Floor East"),
        ScenarioPopSpec(PopulationGroupID.DEAF_HOH, 2, "3rd Floor West"),
        ScenarioPopSpec(PopulationGroupID.BLIND_LOW_VISION, 1, "3rd Floor East"),
        ScenarioPopSpec(PopulationGroupID.MOBILITY_IMPAIRED, 1, "3rd Floor East"),
    ],
    evacuation_teams=2,
)

# ── Task 2: Medium — Campus Earthquake ────────────────────────────────────

SCENARIO_MEDIUM_EARTHQUAKE = Scenario(
    scenario_id="medium_earthquake",
    emergency_type=EmergencyType.EARTHQUAKE,
    initial_severity=Severity.HIGH,
    location="University Campus — Multiple Buildings",
    initial_situation=(
        "A magnitude 5.8 earthquake has struck the campus. "
        "All personnel should drop, cover, and hold. "
        "Aftershock warnings are in effect. "
        "Structural damage reported in the Science Building. "
        "Some overhead lights and ceiling tiles have fallen."
    ),
    populations=[
        ScenarioPopSpec(PopulationGroupID.GENERAL, 20, "Main Campus"),
        ScenarioPopSpec(PopulationGroupID.DEAF_HOH, 3, "Library"),
        ScenarioPopSpec(PopulationGroupID.BLIND_LOW_VISION, 2, "Admin Building"),
        ScenarioPopSpec(PopulationGroupID.COGNITIVE, 2, "Student Center"),
        ScenarioPopSpec(PopulationGroupID.NON_ENGLISH_ES, 4, "Science Building"),
        ScenarioPopSpec(PopulationGroupID.MOBILITY_IMPAIRED, 2, "Library"),
    ],
    evacuation_teams=3,
    phases=[
        SituationPhase(
            phase_id=1,
            description="Aftershock hits. PA system loses power in Library wing.",
            triggers_at_step=10,
            channels_disabled=[ChannelID.PA_SYSTEM],
            new_severity=Severity.CRITICAL,
            extra_info=(
                "Aftershock magnitude 4.2 detected. "
                "Library PA speakers are offline. "
                "Science Building stairwell B is blocked by debris."
            ),
            directive_change="Evacuate Science Building via stairwell A only.",
        ),
        SituationPhase(
            phase_id=2,
            description="All clear for aftershock. PA restored. Begin full evacuation.",
            triggers_at_step=20,
            channels_disabled=[],
            new_severity=Severity.HIGH,
            extra_info=(
                "Aftershock sequence appears over. PA system back online. "
                "Emergency services arriving. Full campus evacuation ordered."
            ),
        ),
    ],
)

# ── Task 3: Hard — Cascading Chemical Emergency ──────────────────────────

SCENARIO_HARD_CHEMICAL = Scenario(
    scenario_id="hard_chemical",
    emergency_type=EmergencyType.CHEMICAL_SPILL,
    initial_severity=Severity.CRITICAL,
    location="Hospital Complex — Buildings 1-3",
    initial_situation=(
        "Hazardous chemical spill in the Hospital Lab (Building 2). "
        "Chlorine gas leak detected; shelter-in-place for Building 2, "
        "evacuate Buildings 1 and 3. Wind direction: east. "
        "PPE required for emergency responders. "
        "Multiple vulnerable populations present including patients."
    ),
    populations=[
        ScenarioPopSpec(PopulationGroupID.GENERAL, 30, "Building 1"),
        ScenarioPopSpec(PopulationGroupID.DEAF_HOH, 4, "Building 1"),
        ScenarioPopSpec(PopulationGroupID.BLIND_LOW_VISION, 3, "Building 3"),
        ScenarioPopSpec(PopulationGroupID.COGNITIVE, 3, "Building 2"),
        ScenarioPopSpec(PopulationGroupID.NON_ENGLISH_ES, 5, "Building 1"),
        ScenarioPopSpec(PopulationGroupID.NON_ENGLISH_ZH, 3, "Building 3"),
        ScenarioPopSpec(PopulationGroupID.MOBILITY_IMPAIRED, 4, "Building 2"),
        ScenarioPopSpec(PopulationGroupID.ELDERLY, 6, "Building 3"),
    ],
    evacuation_teams=4,
    phases=[
        SituationPhase(
            phase_id=1,
            description="Power outage in Building 2. Multiple channels down.",
            triggers_at_step=12,
            channels_disabled=[
                ChannelID.PA_SYSTEM,
                ChannelID.VISUAL_ALARM,
                ChannelID.DIGITAL_SIGNAGE,
            ],
            new_severity=Severity.CRITICAL,
            extra_info=(
                "Power grid failure in Building 2 has knocked out PA, "
                "visual alarms, and digital signage. "
                "Battery backup on SMS gateway has 30 minutes remaining. "
                "Shelter-in-place directive remains for Building 2."
            ),
        ),
        SituationPhase(
            phase_id=2,
            description="Wind shift — Building 3 now in gas plume path.",
            triggers_at_step=22,
            channels_disabled=[
                ChannelID.PA_SYSTEM,
                ChannelID.VISUAL_ALARM,
                ChannelID.DIGITAL_SIGNAGE,
            ],
            new_severity=Severity.CRITICAL,
            extra_info=(
                "URGENT: Wind has shifted north-east. Building 3 is now "
                "in the chlorine gas dispersion path. "
                "Building 3 must shelter-in-place IMMEDIATELY. "
                "Close all windows and doors, seal vents."
            ),
            directive_change=(
                "Building 3: CHANGE from evacuate to shelter-in-place. "
                "Building 1: Continue evacuation east."
            ),
        ),
        SituationPhase(
            phase_id=3,
            description="Partial power restored. SMS congestion clearing.",
            triggers_at_step=35,
            channels_disabled=[ChannelID.VISUAL_ALARM],
            new_severity=Severity.HIGH,
            extra_info=(
                "Emergency generators online for Building 2. "
                "PA system and digital signage restored. "
                "HazMat team has contained primary leak. "
                "Begin phased evacuation of Building 2 patients."
            ),
            directive_change="Building 2: Begin phased evacuation via north exit.",
        ),
    ],
)

# ── Task 4: Expert — Multi-Site Coordinated Response ─────────────────────

SCENARIO_EXPERT_MULTISITE = Scenario(
    scenario_id="expert_multisite",
    emergency_type=EmergencyType.MULTI_SITE,
    initial_severity=Severity.CRITICAL,
    location="City District — School + Community Center",
    initial_situation=(
        "DUAL EMERGENCY: (1) Severe weather tornado warning for Lincoln Elementary "
        "School — immediate shelter required. (2) Gas leak at Riverside Community "
        "Center — evacuate immediately. Both facilities serve vulnerable populations. "
        "Emergency resources are shared across both sites."
    ),
    populations=[
        # School populations
        ScenarioPopSpec(PopulationGroupID.GENERAL, 25, "School - Main Hall"),
        ScenarioPopSpec(PopulationGroupID.DEAF_HOH, 3, "School - Classroom B"),
        ScenarioPopSpec(PopulationGroupID.COGNITIVE, 4, "School - Special Ed Wing"),
        ScenarioPopSpec(PopulationGroupID.NON_ENGLISH_ES, 6, "School - Classroom A"),
        # Community Center populations
        ScenarioPopSpec(PopulationGroupID.GENERAL, 15, "Center - Main Room"),
        ScenarioPopSpec(PopulationGroupID.BLIND_LOW_VISION, 3, "Center - Workshop"),
        ScenarioPopSpec(PopulationGroupID.ELDERLY, 8, "Center - Senior Lounge"),
        ScenarioPopSpec(PopulationGroupID.MOBILITY_IMPAIRED, 5, "Center - Therapy Room"),
        ScenarioPopSpec(PopulationGroupID.NON_ENGLISH_ZH, 4, "Center - Language Class"),
    ],
    evacuation_teams=3,
    phases=[
        SituationPhase(
            phase_id=1,
            description="Tornado touches down near school. Power lost at school.",
            triggers_at_step=15,
            channels_disabled=[
                ChannelID.PA_SYSTEM,
                ChannelID.DIGITAL_SIGNAGE,
                ChannelID.VISUAL_ALARM,
            ],
            new_severity=Severity.CRITICAL,
            extra_info=(
                "Tornado touchdown 0.5 miles from school. "
                "School has lost power — PA, signage, alarms offline. "
                "All school occupants must shelter in interior hallways NOW. "
                "Community Center gas leak worsening — evacuate faster."
            ),
            directive_change="School: shelter in interior hallways. Center: expedite evacuation.",
        ),
        SituationPhase(
            phase_id=2,
            description="Tornado passes. School structural damage. Center gas isolated.",
            triggers_at_step=30,
            channels_disabled=[ChannelID.PA_SYSTEM],
            new_severity=Severity.HIGH,
            extra_info=(
                "Tornado has passed. School roof partially collapsed in east wing. "
                "Begin medical triage at school. "
                "Community Center gas valve shut off — building safe to re-enter "
                "for mobility-impaired who could not evacuate in time."
            ),
            directive_change="School: begin triage and evacuation. Center: all clear pending inspection.",
        ),
    ],
)


SCENARIO_REGISTRY: dict[str, Scenario] = {
    "easy_fire": SCENARIO_EASY_FIRE,
    "medium_earthquake": SCENARIO_MEDIUM_EARTHQUAKE,
    "hard_chemical": SCENARIO_HARD_CHEMICAL,
    "expert_multisite": SCENARIO_EXPERT_MULTISITE,
}
