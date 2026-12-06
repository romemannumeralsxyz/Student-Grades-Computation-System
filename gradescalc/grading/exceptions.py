"""Custom exceptions for the grading package.

Every problem the system expects (a bad score, a broken request, an unknown
grading policy) is raised as a GradeError so the Django views can catch one
base class and show a readable message in the browser.
"""


class GradeError(Exception):
    """Base class for every expected grading problem."""


class ScoreError(GradeError):
    """A single score is missing, not a number, negative, or above the maximum.

    `kind` tells the caller which rule was broken so the page can highlight
    the right input box.
    """

    MISSING = "missing"
    NONNUMERIC = "nonnumeric"
    NEGATIVE = "negative"
    ABOVE_MAX = "above_max"

    def __init__(self, message, kind):
        super().__init__(message)
        self.message = message
        self.kind = kind


class ConfigurationError(GradeError):
    """The request or grading policy itself is not valid (not a score problem)."""
