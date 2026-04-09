"""Population group definitions with accessibility needs and channel mappings.

Grounded in ADA emergency planning, WCAG, and the Common Alerting Protocol (CAP).
"""

from .models import (
    ChannelID,
    PersonProfile,
    PopulationGroup,
    PopulationGroupID,
)

# Maps each group to its appropriate/inappropriate channels and a human-readable
# description of why. Used by rewards.py and graders.py to score agent decisions.

POPULATION_REGISTRY: dict[PopulationGroupID, PopulationGroup] = {
    PopulationGroupID.GENERAL: PopulationGroup(
        group_id=PopulationGroupID.GENERAL,
        label="General Population",
        count=0,
        appropriate_channels=[
            ChannelID.PA_SYSTEM,
            ChannelID.SMS,
            ChannelID.VISUAL_ALARM,
            ChannelID.DIGITAL_SIGNAGE,
        ],
        inappropriate_channels=[],
        needs_description="Standard alerts via any common channel.",
    ),
    PopulationGroupID.DEAF_HOH: PopulationGroup(
        group_id=PopulationGroupID.DEAF_HOH,
        label="Deaf / Hard of Hearing",
        count=0,
        appropriate_channels=[
            ChannelID.SMS,
            ChannelID.VISUAL_ALARM,
            ChannelID.VIBRATION,
            ChannelID.ASL_VIDEO,
            ChannelID.DIGITAL_SIGNAGE,
        ],
        inappropriate_channels=[ChannelID.PA_SYSTEM],
        needs_description=(
            "Visual or tactile alerts only. Audio-only channels are inaccessible. "
            "ASL video is ideal; flashing visual alarms and vibration serve as backups."
        ),
    ),
    PopulationGroupID.BLIND_LOW_VISION: PopulationGroup(
        group_id=PopulationGroupID.BLIND_LOW_VISION,
        label="Blind / Low Vision",
        count=0,
        appropriate_channels=[
            ChannelID.PA_SYSTEM,
            ChannelID.SCREEN_READER_PUSH,
            ChannelID.SMS,
            ChannelID.VIBRATION,
        ],
        inappropriate_channels=[
            ChannelID.VISUAL_ALARM,
            ChannelID.DIGITAL_SIGNAGE,
        ],
        needs_description=(
            "Audio and screen-reader compatible alerts. Visual-only channels "
            "(flashing lights, digital signs) are inaccessible without audio."
        ),
    ),
    PopulationGroupID.COGNITIVE: PopulationGroup(
        group_id=PopulationGroupID.COGNITIVE,
        label="Cognitive Disabilities",
        count=0,
        appropriate_channels=[
            ChannelID.SIMPLIFIED_TEXT,
            ChannelID.PA_SYSTEM,
            ChannelID.VISUAL_ALARM,
            ChannelID.SMS,
        ],
        inappropriate_channels=[],
        needs_description=(
            "Simplified, plain-language alerts with step-by-step instructions. "
            "Avoid complex or multi-part messages. Use 'very_simplified' level."
        ),
    ),
    PopulationGroupID.NON_ENGLISH_ES: PopulationGroup(
        group_id=PopulationGroupID.NON_ENGLISH_ES,
        label="Spanish Speakers",
        count=0,
        appropriate_channels=[
            ChannelID.MULTILINGUAL,
            ChannelID.SMS,
            ChannelID.PA_SYSTEM,
        ],
        inappropriate_channels=[],
        needs_description=(
            "Alerts must be delivered in Spanish. English-only channels "
            "without translation are ineffective."
        ),
    ),
    PopulationGroupID.NON_ENGLISH_ZH: PopulationGroup(
        group_id=PopulationGroupID.NON_ENGLISH_ZH,
        label="Mandarin Speakers",
        count=0,
        appropriate_channels=[
            ChannelID.MULTILINGUAL,
            ChannelID.SMS,
            ChannelID.PA_SYSTEM,
        ],
        inappropriate_channels=[],
        needs_description=(
            "Alerts must be delivered in Mandarin. English-only channels "
            "without translation are ineffective."
        ),
    ),
    PopulationGroupID.MOBILITY_IMPAIRED: PopulationGroup(
        group_id=PopulationGroupID.MOBILITY_IMPAIRED,
        label="Mobility Impaired",
        count=0,
        appropriate_channels=[
            ChannelID.SMS,
            ChannelID.PA_SYSTEM,
            ChannelID.EVACUATION_TEAM,
            ChannelID.SCREEN_READER_PUSH,
        ],
        inappropriate_channels=[],
        needs_description=(
            "Standard alert channels work, but MUST also receive physical "
            "evacuation assistance via evacuation_team dispatch."
        ),
    ),
    PopulationGroupID.ELDERLY: PopulationGroup(
        group_id=PopulationGroupID.ELDERLY,
        label="Elderly",
        count=0,
        appropriate_channels=[
            ChannelID.PA_SYSTEM,
            ChannelID.SMS,
            ChannelID.SIMPLIFIED_TEXT,
            ChannelID.VISUAL_ALARM,
        ],
        inappropriate_channels=[],
        needs_description=(
            "Multi-channel redundancy preferred. Simplified language helps. "
            "May need evacuation assistance if also mobility-impaired."
        ),
    ),
}


def build_people(group_id: PopulationGroupID, count: int, location: str = "Zone A") -> list[PersonProfile]:
    """Generate person profiles for a population group."""
    lang = "en"
    if group_id == PopulationGroupID.NON_ENGLISH_ES:
        lang = "es"
    elif group_id == PopulationGroupID.NON_ENGLISH_ZH:
        lang = "zh"

    label = POPULATION_REGISTRY[group_id].label
    return [
        PersonProfile(
            person_id=f"{group_id.value}_{i}",
            name=f"{label} #{i + 1}",
            group_id=group_id,
            location=location,
            language=lang,
        )
        for i in range(count)
    ]


def make_group(group_id: PopulationGroupID, count: int, location: str = "Zone A") -> PopulationGroup:
    """Create a PopulationGroup with people."""
    template = POPULATION_REGISTRY[group_id].model_copy()
    template.count = count
    template.people = build_people(group_id, count, location)
    return template
