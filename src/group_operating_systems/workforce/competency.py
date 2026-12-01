"""Shared governed proficiency scale used by human and AI-agent capability systems.

Levels 1-5 represent demonstrated proficiency. NOT_ASSESSED is a sentinel
for absent/incomplete evidence and is never a qualifying proficiency.
"""
from enum import StrEnum


class ProficiencyLevel(StrEnum):
    NOT_ASSESSED = "not_assessed"
    NOVICE = "novice"
    BASIC = "basic"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"


PROFICIENCY_RANK = {
    ProficiencyLevel.NOT_ASSESSED: 0,
    ProficiencyLevel.NOVICE: 1,
    ProficiencyLevel.BASIC: 2,
    ProficiencyLevel.INTERMEDIATE: 3,
    ProficiencyLevel.ADVANCED: 4,
    ProficiencyLevel.EXPERT: 5,
}

# Human-readable approved rubric; agent evidence uses the same ordered levels
# but requires technical evaluation evidence rather than human assessor evidence.
PROFICIENCY_DEFINITIONS = {
    ProficiencyLevel.NOT_ASSESSED: "No evidence / not assessed; not a proficiency claim.",
    ProficiencyLevel.NOVICE: "Foundational knowledge; requires close guidance.",
    ProficiencyLevel.BASIC: "Performs standard tasks with periodic review.",
    ProficiencyLevel.INTERMEDIATE: "Independently handles routine work and resolves common exceptions.",
    ProficiencyLevel.ADVANCED: "Handles complex work, reviews others and improves practice.",
    ProficiencyLevel.EXPERT: "Recognized specialist/authority; mentors and defines standards.",
}
