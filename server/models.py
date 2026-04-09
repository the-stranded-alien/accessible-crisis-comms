"""Pydantic models for the Accessible Crisis Communication Hub."""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class ActionType(str, Enum):
    SEND_ALERT = "send_alert"
    CHECK_ACKNOWLEDGMENTS = "check_acknowledgments"
    DISPATCH_EVACUATION = "dispatch_evacuation"
    UPDATE_ALERT = "update_alert"
    REQUEST_SITUATION_UPDATE = "request_situation_update"


class PopulationGroupID(str, Enum):
    GENERAL = "general"
    DEAF_HOH = "deaf_hoh"
    BLIND_LOW_VISION = "blind_low_vision"
    COGNITIVE = "cognitive"
    NON_ENGLISH_ES = "non_english_es"
    NON_ENGLISH_ZH = "non_english_zh"
    MOBILITY_IMPAIRED = "mobility_impaired"
    ELDERLY = "elderly"


class ChannelID(str, Enum):
    PA_SYSTEM = "pa_system"
    SMS = "sms"
    VISUAL_ALARM = "visual_alarm"
    VIBRATION = "vibration"
    SCREEN_READER_PUSH = "screen_reader_push"
    ASL_VIDEO = "asl_video"
    SIMPLIFIED_TEXT = "simplified_text"
    MULTILINGUAL = "multilingual"
    DIGITAL_SIGNAGE = "digital_signage"
    EVACUATION_TEAM = "evacuation_team"


class PriorityLevel(str, Enum):
    CRITICAL = "critical"
    URGENT = "urgent"
    INFORMATIONAL = "informational"


class SimplificationLevel(str, Enum):
    STANDARD = "standard"
    SIMPLIFIED = "simplified"
    VERY_SIMPLIFIED = "very_simplified"


class EmergencyType(str, Enum):
    FIRE = "fire"
    EARTHQUAKE = "earthquake"
    CHEMICAL_SPILL = "chemical_spill"
    ACTIVE_THREAT = "active_threat"
    SEVERE_WEATHER = "severe_weather"
    MULTI_SITE = "multi_site"


class Severity(str, Enum):
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"


# ---------------------------------------------------------------------------
# Sub-models
# ---------------------------------------------------------------------------

class PersonProfile(BaseModel):
    person_id: str
    name: str
    group_id: PopulationGroupID
    location: str = ""
    language: str = "en"
    acknowledged: bool = False


class PopulationGroup(BaseModel):
    group_id: PopulationGroupID
    label: str
    count: int
    appropriate_channels: List[ChannelID]
    inappropriate_channels: List[ChannelID]
    needs_description: str
    people: List[PersonProfile] = Field(default_factory=list)


class AlertRecord(BaseModel):
    step: int
    target_group: PopulationGroupID
    channel: ChannelID
    content: str
    priority_level: PriorityLevel
    language: str = "en"
    simplification_level: SimplificationLevel = SimplificationLevel.STANDARD
    was_appropriate: bool = True


class SituationPhase(BaseModel):
    """A phase in an evolving emergency — channels may degrade, new info appears."""
    phase_id: int
    description: str
    triggers_at_step: int
    channels_disabled: List[ChannelID] = Field(default_factory=list)
    new_severity: Optional[Severity] = None
    extra_info: str = ""
    directive_change: Optional[str] = None


# ---------------------------------------------------------------------------
# Core OpenEnv models
# ---------------------------------------------------------------------------

class CrisisAction(BaseModel):
    """What the agent sends each step."""
    action_type: ActionType
    target_group: Optional[PopulationGroupID] = None
    channel: Optional[ChannelID] = None
    content: Optional[str] = None
    priority_level: PriorityLevel = PriorityLevel.URGENT
    language: str = "en"
    simplification_level: SimplificationLevel = SimplificationLevel.STANDARD


class CrisisObservation(BaseModel):
    """What the agent receives after each step."""
    done: bool = False
    reward: Optional[float] = None
    emergency_type: EmergencyType
    severity: Severity
    location: str
    situation_update: str
    affected_populations: List[PopulationGroup]
    available_channels: List[ChannelID]
    acknowledgments: Dict[str, float] = Field(default_factory=dict)
    time_elapsed_seconds: int = 0
    resources_available: Dict[str, int] = Field(default_factory=dict)
    alerts_sent: List[AlertRecord] = Field(default_factory=list)
    step_count: int = 0
    max_steps: int = 30
    message: str = ""
    metadata: Dict[str, Any] = Field(default_factory=dict)


class CrisisState(BaseModel):
    """Episode metadata for OpenEnv state endpoint."""
    episode_id: str = ""
    step_count: int = 0
    task_id: str = ""
    emergency_type: str = ""
    total_alerts_sent: int = 0
    groups_reached: int = 0
    total_groups: int = 0
    current_severity: str = ""
