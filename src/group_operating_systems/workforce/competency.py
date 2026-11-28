"""Shared competency proficiency scale used by human and AI-agent capability systems."""
from enum import StrEnum


class ProficiencyLevel(StrEnum):
    NOVICE = "novice"
    BASIC = "basic"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"


PROFICIENCY_RANK = {
    ProficiencyLevel.NOVICE: 1,
    ProficiencyLevel.BASIC: 2,
    ProficiencyLevel.INTERMEDIATE: 3,
    ProficiencyLevel.ADVANCED: 4,
    ProficiencyLevel.EXPERT: 5,
}
