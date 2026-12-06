# OOP Implementation Summary

All paths are inside `gradescalc/grading/` unless stated.

| Required concept | File | Class and method | Where Django uses it |
|---|---|---|---|
| **Classes and objects** (at least 4) | `assessments.py`, `calculators.py`, `subjects.py`, `gradebook.py`, `transmutation.py` | `Assessment`, `ExaminationScore`, `GradeCalculator` (and children), `Transmuter` (and children), `Subject`, `SubjectGroup`, `TermResult`, `Student`, `GradeBook`, `PdfReport` | `views.compute` and `views.report` call `evaluate_payload()`, which creates a `GradeBook` full of `Subject`, calculator and `Assessment` objects for every request |
| **Encapsulation** | `assessments.py` | `Assessment._score` is private; the `score` property setter validates every value and never keeps a bad one | Every typed score passes through it |
| | `calculators.py` | `GradeCalculator.weights` returns a copy, so outside code cannot change a policy; `_check_weights()` enforces a 100% total | Policies shown on the page come from `policy_catalog()` |
| | `gradebook.py` | `Student.name` and `Student.section` setters clean and validate text | Student fields in the PDF |
| **Inheritance** (1 parent, 2+ children) | `calculators.py` | Parent `GradeCalculator`. Children `RegularCalculator`, `SkillsCalculator`, `TechProCalculator`, `FieldExposureCalculator`, `NoExamCalculator` (with grandchildren `ResearchCalculator`, `ImmersionCalculator`) share `initial_grade()` and weights checking | `build_calculator(key, transmuter)` |
| | `transmutation.py` | Parent `Transmuter`; children `AdjustedTransmuter`, `ZeroBasedTransmuter` | `get_transmuter(mode)` |
| | `exceptions.py` | `GradeError` parent; `ScoreError`, `ConfigurationError` children | `views.py` catches `GradeError` |
| **Polymorphism** (overridden method) | `calculators.py` | `calculate_grade()` is called on any calculator through one interface. `NoExamCalculator.calculate_grade()` overrides the parent so an EX score can never affect Research or Work Immersion. Each child's `WEIGHTS` gives different results for the same scores (test T4: 83, 80, 74) | `Subject._evaluate_term()` in `subjects.py` |
| | `transmutation.py` | `transmute()` is overridden by `AdjustedTransmuter` and `ZeroBasedTransmuter` | Called inside `calculate_grade()` |
| **Exception handling** (custom exception) | `exceptions.py` | `ScoreError` (kinds: missing, nonnumeric, negative, above_max) and `ConfigurationError` | `Assessment.parse_score()` raises it; `Subject._evaluate_term()` catches it and records a message; `views.compute` returns JSON errors; `views.report` returns a 400 message |

## Validation rules (guide requirement: reject bad scores)

Implemented in `Assessment.parse_score()`:

* missing (blank) -> "score is missing."
* nonnumeric (`abc`, `NaN`, `1e5`) -> "'abc' is not a number. Use digits only..."
* negative -> "score cannot be negative."
* above maximum (over 100) -> "score is above the maximum of 100."

A term with some scores typed and others blank reports the missing ones. A
completely blank term is simply "not entered yet".

## Defense preparation: files to open

* Change a weight: `calculators.py`, the `WEIGHTS` dictionary of a child class.
* Change the passing grade: `transmutation.py`, `PASSING_GRADE`.
* Change a remark or descriptor: `gradebook.py`, `descriptor()` or `_general_average()`.
* Add a subject to the default page: `catalog.py`.
* Trace one form submission: `static/js/app.js` `compute()` ->
  `views.compute` -> `evaluate_payload()` -> `GradeBook.from_payload()` ->
  `Subject._evaluate_term()` -> `calculator.calculate_grade()`.
