"""Assessment classes: one validated score, and the Examinations helper."""
import math
import re
from decimal import Decimal

from .exceptions import ScoreError
from .transmutation import round_half_up

MIN_SCORE = Decimal("0")
MAX_SCORE = Decimal("100")

# Digits with an optional sign and an optional decimal point. This blocks
# things Decimal() would normally accept such as "NaN", "Infinity" or "1e5".
_NUMBER = re.compile(r"^[+-]?(\d+(\.\d*)?|\.\d+)$")


def is_blank(raw):
    """True when the learner has not typed anything yet."""
    return raw is None or (isinstance(raw, str) and raw.strip() == "")


class Assessment:
    """One graded component of a term (WW, PT or EX).

    The score is a percentage from 0 to 100. It is stored in a private
    attribute and can only be changed through the `score` property, which
    validates every value (encapsulation).
    """

    def __init__(self, code, label, raw_score):
        self._code = code
        self._label = label
        self._score = None
        self.score = raw_score  # runs the validating setter

    @property
    def code(self):
        return self._code

    @property
    def label(self):
        return self._label

    @property
    def score(self):
        return self._score

    @score.setter
    def score(self, raw):
        self._score = self.parse_score(raw)

    @staticmethod
    def parse_score(raw):
        """Convert raw input to a Decimal or raise ScoreError with a clear reason."""
        if is_blank(raw):
            raise ScoreError("score is missing.", ScoreError.MISSING)

        if isinstance(raw, bool):
            raise ScoreError("score must be a number.", ScoreError.NONNUMERIC)

        if isinstance(raw, (int, float)):
            if isinstance(raw, float) and not math.isfinite(raw):
                raise ScoreError("score must be a number.", ScoreError.NONNUMERIC)
            value = Decimal(str(raw))
        elif isinstance(raw, str):
            text = raw.strip()
            if not _NUMBER.match(text):
                shown = text if len(text) <= 12 else text[:12] + "..."
                raise ScoreError(
                    f"'{shown}' is not a number. Use digits only, like 85 or 92.5.",
                    ScoreError.NONNUMERIC,
                )
            value = Decimal(text)
        else:
            raise ScoreError("score must be a number.", ScoreError.NONNUMERIC)

        if value < MIN_SCORE:
            raise ScoreError("score cannot be negative.", ScoreError.NEGATIVE)
        if value > MAX_SCORE:
            raise ScoreError(
                f"score is above the maximum of {MAX_SCORE}.", ScoreError.ABOVE_MAX
            )
        return value


class ExaminationScore:
    """Combines Summative Test 1, Summative Test 2 and the Term Exam.

    DepEd Order 015, s. 2026 splits the Examinations component as
    30% ST1 + 30% ST2 + 40% Term Exam.
    """

    PARTS = (
        ("ST1", "Summative Test 1", Decimal("0.30")),
        ("ST2", "Summative Test 2", Decimal("0.30")),
        ("TE", "Term Exam", Decimal("0.40")),
    )

    def __init__(self, st1, st2, term_exam):
        raws = (st1, st2, term_exam)
        self._parts = []
        for (code, label, weight), raw in zip(self.PARTS, raws):
            try:
                self._parts.append((Assessment(code, label, raw), weight))
            except ScoreError as exc:
                raise ScoreError(f"{label}: {exc.message}", exc.kind) from exc

    def combined(self):
        """The Examinations percentage score, rounded to 2 decimals."""
        total = sum(a.score * w for a, w in self._parts)
        return round_half_up(total, 2)
