"""Communication channel definitions and compatibility rules."""

from __future__ import annotations

from dataclasses import dataclass

from .models import ChannelID, PopulationGroupID

# Channels that require electrical power — disabled during power outages.
POWER_DEPENDENT: set[ChannelID] = {
    ChannelID.PA_SYSTEM,
    ChannelID.VISUAL_ALARM,
    ChannelID.DIGITAL_SIGNAGE,
    ChannelID.SCREEN_READER_PUSH,
}

# Channels that need cellular/network — may degrade under heavy load or tower damage.
NETWORK_DEPENDENT: set[ChannelID] = {
    ChannelID.SMS,
    ChannelID.MULTILINGUAL,
    ChannelID.SCREEN_READER_PUSH,
    ChannelID.ASL_VIDEO,
}

# All channels that exist in the system.
ALL_CHANNELS: list[ChannelID] = list(ChannelID)


@dataclass(frozen=True)
class ChannelInfo:
    channel_id: ChannelID
    label: str
    modality: str  # "audio", "visual", "tactile", "text", "physical", "video"
    requires_power: bool
    requires_network: bool
    latency_seconds: int  # typical dispatch latency
    capacity: int  # max simultaneous recipients (-1 = unlimited)


CHANNEL_CATALOG: dict[ChannelID, ChannelInfo] = {
    ChannelID.PA_SYSTEM: ChannelInfo(
        channel_id=ChannelID.PA_SYSTEM,
        label="Public Address System",
        modality="audio",
        requires_power=True,
        requires_network=False,
        latency_seconds=2,
        capacity=-1,
    ),
    ChannelID.SMS: ChannelInfo(
        channel_id=ChannelID.SMS,
        label="SMS Text Message",
        modality="text",
        requires_power=False,
        requires_network=True,
        latency_seconds=5,
        capacity=-1,
    ),
    ChannelID.VISUAL_ALARM: ChannelInfo(
        channel_id=ChannelID.VISUAL_ALARM,
        label="Visual Alarm (Flashing Lights)",
        modality="visual",
        requires_power=True,
        requires_network=False,
        latency_seconds=1,
        capacity=-1,
    ),
    ChannelID.VIBRATION: ChannelInfo(
        channel_id=ChannelID.VIBRATION,
        label="Vibration Alert (Wearables)",
        modality="tactile",
        requires_power=False,
        requires_network=True,
        latency_seconds=3,
        capacity=-1,
    ),
    ChannelID.SCREEN_READER_PUSH: ChannelInfo(
        channel_id=ChannelID.SCREEN_READER_PUSH,
        label="Screen Reader Push Notification",
        modality="audio",
        requires_power=True,
        requires_network=True,
        latency_seconds=4,
        capacity=-1,
    ),
    ChannelID.ASL_VIDEO: ChannelInfo(
        channel_id=ChannelID.ASL_VIDEO,
        label="ASL Video Dispatch",
        modality="video",
        requires_power=False,
        requires_network=True,
        latency_seconds=10,
        capacity=50,
    ),
    ChannelID.SIMPLIFIED_TEXT: ChannelInfo(
        channel_id=ChannelID.SIMPLIFIED_TEXT,
        label="Simplified Plain-Language Text",
        modality="text",
        requires_power=False,
        requires_network=True,
        latency_seconds=5,
        capacity=-1,
    ),
    ChannelID.MULTILINGUAL: ChannelInfo(
        channel_id=ChannelID.MULTILINGUAL,
        label="Multilingual Broadcast",
        modality="text",
        requires_power=False,
        requires_network=True,
        latency_seconds=8,
        capacity=-1,
    ),
    ChannelID.DIGITAL_SIGNAGE: ChannelInfo(
        channel_id=ChannelID.DIGITAL_SIGNAGE,
        label="Digital Signage Displays",
        modality="visual",
        requires_power=True,
        requires_network=False,
        latency_seconds=3,
        capacity=-1,
    ),
    ChannelID.EVACUATION_TEAM: ChannelInfo(
        channel_id=ChannelID.EVACUATION_TEAM,
        label="Physical Evacuation Team",
        modality="physical",
        requires_power=False,
        requires_network=False,
        latency_seconds=60,
        capacity=3,
    ),
}


def is_channel_appropriate(channel: ChannelID, group: PopulationGroupID) -> bool:
    """Check whether a channel is in the appropriate list for a population group."""
    from .populations import POPULATION_REGISTRY
    reg = POPULATION_REGISTRY[group]
    return channel in reg.appropriate_channels


def is_channel_inappropriate(channel: ChannelID, group: PopulationGroupID) -> bool:
    """Check whether a channel is explicitly inappropriate for a group."""
    from .populations import POPULATION_REGISTRY
    reg = POPULATION_REGISTRY[group]
    return channel in reg.inappropriate_channels


def get_operational_channels(
    disabled: set[ChannelID] | None = None,
) -> list[ChannelID]:
    """Return channels that are currently operational."""
    disabled = disabled or set()
    return [ch for ch in ALL_CHANNELS if ch not in disabled]
