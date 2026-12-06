"""Subject, SubjectGroup and TermResult: where the scores become grades."""
from decimal import Decimal

from .assessments import Assessment, is_blank, round_half_up
from .calculators import COMPONENT_LABELS
from .exceptions import ScoreError

TERM_COUNT = 3
COMPONENT_INDEX = {"WW": 0, "PT": 1, "EX": 2}


class TermResult:
    """The outcome of one term for one subject."""

    OFF = "off"      # the subject does not run in this term
    BLANK = "blank"  # nothing typed yet
    OK = "ok"        # a term grade was computed
    ERROR = "error"  # at least one score was rejected

    def __init__(self, status, grade=None, errors=None):
        self.status = status
        self.grade = grade
        self.errors = errors or []


class Subject:
    """One learning area with its own grading policy (calculator)."""

    def __init__(self, row_id, name, calculator, active_terms, scores, group=""):
        self._row_id = row_id
        self._name = name
        self._calculator = calculator
        self._active = list(active_terms)
        self._scores = scores
        self._group = group
        self._results = None

    @property
    def row_id(self):
        return self._row_id

    @property
    def name(self):
        return self._name

    @property
    def group(self):
        return self._group

    @property
    def calculator(self):
        return self._calculator

    @property
    def active_terms(self):
        return list(self._active)

    def _evaluate_term(self, term):
        if not self._active[term]:
            return TermResult(TermResult.OFF)

        required = self._calculator.required_components
        raws = {c: self._scores[term][COMPONENT_INDEX[c]] for c in required}
        if all(is_blank(v) for v in raws.values()):
            return TermResult(TermResult.BLANK)

        assessments, errors = {}, []
        for code in required:
            try:
                assessments[code] = Assessment(code, COMPONENT_LABELS[code], raws[code])
            except ScoreError as exc:
                errors.append(
                    {
                        "row": self._row_id,
                        "term": term,
                        "field": code,
                        "kind": exc.kind,
                        "message": f"{self._name}, T{term + 1}, {code}: {exc.message}",
                    }
                )
        if errors:
            return TermResult(TermResult.ERROR, errors=errors)

        grade = self._calculator.calculate_grade(assessments)
        return TermResult(TermResult.OK, grade=grade)

    @property
    def term_results(self):
        if self._results is None:
            self._results = [self._evaluate_term(t) for t in range(TERM_COUNT)]
        return self._results

    @property
    def term_grades(self):
        return [r.grade for r in self.term_results]

    @property
    def errors(self):
        return [e for r in self.term_results for e in r.errors]

    @property
    def final_grade(self):
        """Average of the term grades computed so far (None if there are none)."""
        grades = [r.grade for r in self.term_results if r.status == TermResult.OK]
        if not grades:
            return None
        return int(round_half_up(Decimal(sum(grades)) / len(grades), 0))

    @property
    def is_complete(self):
        """True when every term this subject runs in has a grade."""
        active = [
            r for r, on in zip(self.term_results, self._active) if on
        ]
        return bool(active) and all(r.status == TermResult.OK for r in active)


class SubjectGroup:
    """A learning area made of parts, such as MAPEH or Effective Communication
    and Mabisang Komunikasyon. Its grade is the average of its parts."""

    def __init__(self, name, members):
        self._name = name
        self._members = list(members)

    @property
    def name(self):
        return self._name

    @property
    def members(self):
        return list(self._members)

    def term_grade(self, term):
        grades = [m.term_grades[term] for m in self._members]
        if not grades or any(g is None for g in grades):
            return None
        return int(round_half_up(Decimal(sum(grades)) / len(grades), 0))

    @property
    def term_grades(self):
        return [self.term_grade(t) for t in range(TERM_COUNT)]

    @property
    def final_grade(self):
        finals = [m.final_grade for m in self._members]
        if not finals or any(f is None for f in finals):
            return None
        return int(round_half_up(Decimal(sum(finals)) / len(finals), 0))

    @property
    def is_complete(self):
        return all(m.is_complete for m in self._members)
