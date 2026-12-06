"""Grade calculators: one parent class and one child class per grading policy.

DepEd Order 015, s. 2026 gives each learning area its own weights for
Written or Oral Works (WW), Product or Performance Tasks (PT) and
Examinations (EX). Each child class below carries one set of weights, and
every one of them is used through the same method: calculate_grade().
"""
from decimal import Decimal

from .assessments import round_half_up
from .exceptions import ConfigurationError, ScoreError

COMPONENTS = ("WW", "PT", "EX")
COMPONENT_LABELS = {
    "WW": "Written or Oral Works",
    "PT": "Product or Performance Tasks",
    "EX": "Examinations",
}


class GradeCalculator:
    """Parent class. Computes a term grade from validated assessments."""

    key = "base"
    title = "Base calculator"
    applies_to = ""
    WEIGHTS = {"WW": 0, "PT": 0, "EX": 0}

    def __init__(self, transmuter):
        self._transmuter = transmuter
        self._check_weights()

    def _check_weights(self):
        total = sum(self.WEIGHTS.values())
        if total != 100:
            raise ConfigurationError(
                f"{self.title}: category weights must total 100%, not {total}%."
            )

    @property
    def weights(self):
        """A copy of the weights, so outside code cannot change the policy."""
        return dict(self.WEIGHTS)

    @property
    def required_components(self):
        return tuple(code for code in COMPONENTS if self.WEIGHTS[code] > 0)

    @property
    def transmuter(self):
        return self._transmuter

    def initial_grade(self, assessments):
        """Weighted sum of the percentage scores, rounded to 2 decimals."""
        total = Decimal(0)
        for code in self.required_components:
            assessment = assessments.get(code)
            if assessment is None:
                raise ScoreError(f"{code} score is missing.", ScoreError.MISSING)
            total += assessment.score * Decimal(self.WEIGHTS[code]) / 100
        return round_half_up(total, 2)

    def calculate_grade(self, assessments):
        """Initial grade -> transmuted term grade (a whole number)."""
        return self._transmuter.transmute(self.initial_grade(assessments))

    @classmethod
    def describe(cls):
        return {
            "key": cls.key,
            "title": cls.title,
            "applies_to": cls.applies_to,
            "weights": dict(cls.WEIGHTS),
            "components": [c for c in COMPONENTS if cls.WEIGHTS[c] > 0],
        }


class RegularCalculator(GradeCalculator):
    key = "regular"
    title = "Core and academic"
    applies_to = (
        "English, Filipino, Mathematics, Science, Araling Panlipunan, Values "
        "Education, SHS core subjects and academic electives"
    )
    WEIGHTS = {"WW": 20, "PT": 50, "EX": 30}


class SkillsCalculator(GradeCalculator):
    key = "skills"
    title = "Skills based"
    applies_to = (
        "MAPEH (Music, Arts, PE, Health), TLE, and the Arts, Sports and "
        "Health and Wellness electives"
    )
    WEIGHTS = {"WW": 20, "PT": 60, "EX": 20}


class TechProCalculator(GradeCalculator):
    key = "techpro"
    title = "TechPro elective"
    applies_to = "TechPro electives"
    WEIGHTS = {"WW": 15, "PT": 65, "EX": 20}


class FieldExposureCalculator(GradeCalculator):
    key = "exposure"
    title = "Field exposure"
    applies_to = "Field exposure, arts apprenticeship and creative production"
    WEIGHTS = {"WW": 15, "PT": 70, "EX": 15}


class NoExamCalculator(GradeCalculator):
    """Parent of the policies that have no Examinations component.

    It overrides calculate_grade() so an EX score, even if one is sent, is
    ignored and can never change the result.
    """

    key = "noexam"
    title = "No examination policy"

    def calculate_grade(self, assessments):
        usable = {c: a for c, a in assessments.items() if c in self.required_components}
        return super().calculate_grade(usable)


class ResearchCalculator(NoExamCalculator):
    key = "research"
    title = "Research and design"
    applies_to = "Research electives and Design and Innovation"
    WEIGHTS = {"WW": 40, "PT": 60, "EX": 0}


class ImmersionCalculator(NoExamCalculator):
    key = "immersion"
    title = "Work Immersion"
    applies_to = "Work Immersion"
    WEIGHTS = {"WW": 20, "PT": 80, "EX": 0}


CALCULATORS = {
    cls.key: cls
    for cls in (
        RegularCalculator,
        SkillsCalculator,
        TechProCalculator,
        FieldExposureCalculator,
        ResearchCalculator,
        ImmersionCalculator,
    )
}


def build_calculator(key, transmuter):
    """Create the calculator object for a policy key."""
    try:
        calculator_class = CALCULATORS[key]
    except KeyError:
        raise ConfigurationError(f"Unknown grading policy '{key}'.") from None
    return calculator_class(transmuter)


def policy_catalog():
    """Describe every policy so the page can show weights from one source."""
    return {key: cls.describe() for key, cls in CALCULATORS.items()}
