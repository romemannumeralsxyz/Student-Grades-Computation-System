"""Transmutation strategies (initial grade -> term grade).

Two strategies share one interface, so the rest of the system never needs to
know which school year rule is active:
  * AdjustedTransmuter  - SY 2026-2027 adjusted table (initial 70 becomes 75).
  * ZeroBasedTransmuter - SY 2027-2028 onward, no transmutation, minimum 60.
"""
from decimal import ROUND_HALF_UP, Decimal

from .exceptions import ConfigurationError

PASSING_GRADE = 75
MINIMUM_REPORTED_GRADE = 60


def round_half_up(value, places=0):
    """Round the way report cards do (0.5 goes up). Python's round() does not."""
    exp = Decimal(1).scaleb(-places)
    return Decimal(value).quantize(exp, rounding=ROUND_HALF_UP)


class Transmuter:
    """Parent class. Child classes override transmute()."""

    mode = "base"
    label = "Base"

    def transmute(self, initial_grade):
        raise NotImplementedError("Child classes must implement transmute().")


class AdjustedTransmuter(Transmuter):
    """Adjusted transmutation table for School Year 2026-2027."""

    mode = "adjusted"
    label = "Adjusted table (SY 2026 to 2027)"

    # Lower bound of each initial grade band for term grades 60 to 74.
    _LOWER_BOUNDS = [
        Decimal(x)
        for x in (
            "0", "4.68", "9.35", "14.01", "18.68", "23.35", "28.01", "32.68",
            "37.34", "42.01", "46.67", "51.34", "56.01", "60.67", "65.34",
        )
    ]
    _STEP = Decimal("1.18")

    def transmute(self, initial_grade):
        x = round_half_up(initial_grade, 2)
        if x >= 70:
            grade = 75 + int((x - 70) / self._STEP)  # int() floors positives
            return min(100, grade)
        grade = 60
        for index, bound in enumerate(self._LOWER_BOUNDS):
            if x >= bound:
                grade = 60 + index
        return grade


class ZeroBasedTransmuter(Transmuter):
    """Zero based grading: the initial grade is the term grade (minimum 60)."""

    mode = "zero"
    label = "Zero based (SY 2027 to 2028)"

    def transmute(self, initial_grade):
        grade = int(round_half_up(initial_grade, 0))
        return max(MINIMUM_REPORTED_GRADE, min(100, grade))


_TRANSMUTERS = {cls.mode: cls for cls in (AdjustedTransmuter, ZeroBasedTransmuter)}


def get_transmuter(mode):
    try:
        return _TRANSMUTERS[mode]()
    except KeyError:
        raise ConfigurationError(f"Unknown grading mode '{mode}'.") from None


def transmuter_choices():
    return [{"mode": m, "label": cls.label} for m, cls in _TRANSMUTERS.items()]
