"""Student, GradeBook and the entry point used by the Django views."""
from decimal import Decimal

from .assessments import ExaminationScore, round_half_up
from .calculators import build_calculator
from .exceptions import ConfigurationError, GradeError, ScoreError
from .subjects import TERM_COUNT, Subject, SubjectGroup, TermResult
from .transmutation import PASSING_GRADE, get_transmuter

MAX_ROWS = 40
MAX_NAME = 120
LEVELS = ("jhs", "shs")


def descriptor(grade):
    """Qualitative descriptor from DepEd Order 015, s. 2026."""
    if grade >= 90:
        return "Advancing"
    if grade >= 80:
        return "Benchmarking"
    if grade >= 75:
        return "Connecting"
    if grade >= 65:
        return "Developing"
    return "Emerging"


class Student:
    """The learner the report is for. Name and section are validated on set."""

    LIMIT = 80

    def __init__(self, name="", section=""):
        self._name = ""
        self._section = ""
        self.name = name
        self.section = section

    @staticmethod
    def _clean(value, label):
        if value is None:
            return ""
        if not isinstance(value, str):
            raise ConfigurationError(f"{label} must be text.")
        value = " ".join(value.split())
        if len(value) > Student.LIMIT:
            raise ConfigurationError(
                f"{label} is too long. Keep it under {Student.LIMIT} characters."
            )
        return value

    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, value):
        self._name = self._clean(value, "Student name")

    @property
    def section(self):
        return self._section

    @section.setter
    def section(self, value):
        self._section = self._clean(value, "Section")


class GradeBook:
    """All subjects of one student. Turns them into a JSON friendly result."""

    def __init__(self, student, level, subjects, transmuter, track="", grade_level=None):
        self._student = student
        self._level = level
        self._track = track
        self._grade_level = grade_level
        self._subjects = list(subjects)
        self._transmuter = transmuter

    # ---------- building from a request ----------
    @classmethod
    def from_payload(cls, data):
        if not isinstance(data, dict):
            raise ConfigurationError("The request body must be a JSON object.")

        level = data.get("level")
        if level not in LEVELS:
            raise ConfigurationError("Level must be 'jhs' or 'shs'.")
        track = data.get("track") or ""
        if level == "shs" and track not in ("acad", "techpro"):
            raise ConfigurationError("Track must be 'acad' or 'techpro'.")
        grade_level = data.get("grade_level")
        if level == "shs" and grade_level not in (11, 12):
            raise ConfigurationError("Grade level must be 11 or 12.")

        transmuter = get_transmuter(data.get("mode") or "adjusted")
        student_data = data.get("student") or {}
        if not isinstance(student_data, dict):
            raise ConfigurationError("Student details are not valid.")
        student = Student(student_data.get("name", ""), student_data.get("section", ""))

        rows = data.get("rows")
        if not isinstance(rows, list) or not rows:
            raise ConfigurationError("There are no subjects to compute.")
        if len(rows) > MAX_ROWS:
            raise ConfigurationError(f"Too many subjects (the limit is {MAX_ROWS}).")

        subjects = [cls._build_subject(i, raw, transmuter) for i, raw in enumerate(rows)]
        return cls(student, level, subjects, transmuter, track, grade_level)

    @staticmethod
    def _build_subject(index, raw, transmuter):
        if not isinstance(raw, dict):
            raise ConfigurationError(f"Subject {index + 1} is not valid.")
        row_id = str(raw.get("id") or f"r{index + 1}")[:40]

        name = raw.get("name")
        name = " ".join(name.split()) if isinstance(name, str) else ""
        if len(name) > MAX_NAME:
            raise ConfigurationError(f"Subject names are limited to {MAX_NAME} characters.")
        if not name:
            name = "Elective (not chosen yet)"

        group = raw.get("group") or ""
        if not isinstance(group, str) or len(group) > MAX_NAME:
            raise ConfigurationError("Group name is not valid.")

        calculator = build_calculator(raw.get("policy") or "regular", transmuter)

        terms = raw.get("terms")
        if not (isinstance(terms, list) and len(terms) == TERM_COUNT):
            terms = [True] * TERM_COUNT
        terms = [bool(t) for t in terms]
        if not any(terms):
            raise ConfigurationError(f"{name} must run in at least one term.")

        scores = raw.get("scores")
        if not (isinstance(scores, list) and len(scores) == TERM_COUNT):
            raise ConfigurationError(f"{name}: scores must be 3 terms of WW, PT and EX.")
        for term_scores in scores:
            if not (isinstance(term_scores, list) and len(term_scores) == 3):
                raise ConfigurationError(f"{name}: each term needs WW, PT and EX values.")
            for value in term_scores:
                if value is not None and not isinstance(value, (str, int, float, bool)):
                    raise ConfigurationError(f"{name}: a score value is not valid.")

        return Subject(row_id, name, calculator, terms, scores, group)

    # ---------- computing ----------
    def _units(self):
        """Subjects with a group become one unit (the group); others stand alone."""
        units, groups = [], {}
        for subject in self._subjects:
            if subject.group:
                if subject.group not in groups:
                    groups[subject.group] = []
                    units.append(("group", subject.group))
                groups[subject.group].append(subject)
            else:
                units.append(("subject", subject))
        built = []
        for kind, item in units:
            if kind == "group":
                built.append(SubjectGroup(item, groups[item]))
            else:
                built.append(item)
        return built

    def compute(self):
        units = self._units()
        rows, errors = [], []
        for subject in self._subjects:
            weights = subject.calculator.weights
            errors.extend(subject.errors)
            rows.append(
                {
                    "id": subject.row_id,
                    "name": subject.name,
                    "group": subject.group,
                    "policy": subject.calculator.key,
                    "weights": weights,
                    "active_terms": subject.active_terms,
                    "term_grades": subject.term_grades,
                    "term_status": [r.status for r in subject.term_results],
                    "final": subject.final_grade,
                    "complete": subject.is_complete,
                    "errors": subject.errors,
                }
            )

        groups = {
            u.name: {
                "term_grades": u.term_grades,
                "final": u.final_grade,
                "complete": u.is_complete,
            }
            for u in units
            if isinstance(u, SubjectGroup)
        }

        return {
            "rows": rows,
            "groups": groups,
            "general": self._general_average(units),
            "errors": [e["message"] for e in errors],
            "has_errors": bool(errors),
            "has_grades": any(r["final"] is not None for r in rows),
        }

    def _general_average(self, units):
        finals = [u.final_grade for u in units if u.final_grade is not None]
        complete = all(u.is_complete for u in units)
        general = {
            "average": None,
            "status": "EMPTY",
            "descriptor": "",
            "complete": complete,
            "units": len(units),
            "computed": len(finals),
            "below": 0,
            "note": "Type your scores to see the general average.",
            "passing_grade": PASSING_GRADE,
        }
        if not finals:
            return general

        average = int(round_half_up(Decimal(sum(finals)) / len(finals), 0))
        below = sum(1 for f in finals if f < PASSING_GRADE)
        general.update(
            average=average,
            status="PASSED" if average >= PASSING_GRADE else "FAILED",
            descriptor=descriptor(average),
            below=below,
        )
        if not complete:
            general["note"] = (
                f"Running average. {len(finals)} of {len(units)} learning areas "
                "have a grade so far."
            )
        elif below == 0:
            general["note"] = "Every learning area meets the passing grade of 75."
        elif below <= 2:
            general["note"] = (
                f"Below 75 in {below} learning area{'s' if below > 1 else ''}. "
                "DepEd Order 015, s. 2026 sends the learner to Summer Remedial Class."
            )
        else:
            general["note"] = (
                f"Below 75 in {below} learning areas. DepEd Order 015, s. 2026 "
                "retains learners who fail more than two."
            )
        return general

    # ---------- read only details used by the PDF ----------
    @property
    def student(self):
        return self._student

    @property
    def level(self):
        return self._level

    @property
    def track(self):
        return self._track

    @property
    def grade_level(self):
        return self._grade_level

    @property
    def transmuter(self):
        return self._transmuter


def evaluate_payload(data):
    """Compute grades and the optional Examinations helper for one request.

    Raises GradeError for anything the user can fix. Views turn it into a
    readable message.
    """
    book = GradeBook.from_payload(data)
    result = book.compute()
    result["ex_helper"] = _evaluate_ex_helper(data.get("ex_helper"))
    return book, result


def _evaluate_ex_helper(raw):
    out = {"value": None, "error": None}
    if not isinstance(raw, dict):
        return out
    parts = [raw.get("st1"), raw.get("st2"), raw.get("te")]
    if all(p is None or (isinstance(p, str) and not p.strip()) for p in parts):
        return out
    try:
        out["value"] = str(ExaminationScore(*parts).combined())
    except ScoreError as exc:
        out["error"] = exc.message
    except GradeError as exc:  # pragma: no cover - defensive
        out["error"] = str(exc)
    return out
