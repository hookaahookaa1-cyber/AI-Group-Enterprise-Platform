"""Owner-approved shared competency rubric for human and AI-agent capability evidence.

The level semantics are shared; evidence methods and decisions remain workforce-type
specific. Level 0 represents absence of an assessed/verified proficiency, not a
positive competence claim.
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


PROFICIENCY_RUBRIC = {
    ProficiencyLevel.NOT_ASSESSED: "No evidence / not assessed.",
    ProficiencyLevel.NOVICE: "Foundational knowledge; requires close guidance.",
    ProficiencyLevel.BASIC: "Performs standard tasks with periodic review.",
    ProficiencyLevel.INTERMEDIATE: "Independently handles routine work and resolves common exceptions.",
    ProficiencyLevel.ADVANCED: "Handles complex work, reviews others and improves practice.",
    ProficiencyLevel.EXPERT: "Recognized specialist/authority; mentors and defines standards.",
}


def is_assessed_proficiency(level: ProficiencyLevel | str) -> bool:
    """Return whether a level asserts assessed proficiency rather than missing evidence."""
    return ProficiencyLevel(level) != ProficiencyLevel.NOT_ASSESSED
