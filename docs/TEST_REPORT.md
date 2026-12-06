# Test Report

Environment: Python 3.12, Django 5.2.19, ReportLab 5.0.1.
Automated run: `python manage.py test` -> **24 tests, all passed**.
The six documented cases below are tests T1 to T6 in `gradescalc/tests.py`.

| # | Type | Input | Expected result | Actual result | Pass/Fail |
|---|---|---|---|---|---|
| T1 | Normal operation | English, T1: WW 90, PT 85, EX 80 (Regular policy, adjusted table) | Initial grade 84.50, term grade 87 | Initial 84.50, term grade 87 | Pass |
| T2 | Boundary input | All scores 0; all scores 100; initial grades 70.00, 69.99, 99.50, 0.00 | 60; 100; 75, 74, 100, 60. 0 and 100 accepted | 60; 100; 75, 74, 100, 60 | Pass |
| T3 | Invalid input | Scores `""`, `None`, `abc`, `NaN`, `1e5`, `-5`, `100.01`, `101` | Each rejected with a `ScoreError` of the right kind and a message | missing, missing, nonnumeric, nonnumeric, nonnumeric, negative, above_max, above_max | Pass |
| T4 | Polymorphism | Same scores WW 90 / PT 70 / EX 100 through Regular, Skills and Immersion calculators (zero based) | Different results: 83, 80, 74 | 83, 80, 74 | Pass |
| T5 | Exception handling | API request with an unknown grading mode; unknown policy key | HTTP 400 with the readable message "Unknown grading mode"; `GradeError` raised for a made up policy | 400 and message shown; `GradeError` raised | Pass |
| T6 | Business rule | Every policy's weights; the base class with no weights | Each policy totals exactly 100%; base class raises `ConfigurationError` | All 6 policies total 100; base class refused | Pass |

## Extra cases (also automated)

| Test | What it proves |
|---|---|
| Encapsulation | A bad score never replaces a good one; editing `weights` changes only a copy |
| No exam policy | Work Immersion ignores EX (80 / 90 / EX 0 -> 88) |
| Examination helper | ST1 80, ST2 90, TE 70 -> 79.00; a blank part names the missing test |
| Zero based mode | 84.50 -> 85; 12.00 -> 60 (minimum reported grade) |
| Full year + MAPEH group | MAPEH is averaged from 4 parts and counted once in the general average (8 units) |
| Three failed subjects | Note says DepEd retains learners who fail more than two |
| Partial term | WW typed only -> PT and EX flagged as missing |
| Blank sheet | No errors, status EMPTY |
| Bad payloads | Empty, wrong level, no rows, wrong grade level all rejected |
| SHS academic elective | Elective 2 runs in T2 only |
| Pages | Home, JHS, SHS pickers and workspaces return 200; JHS has no grade picker; unknown track and grade 10 return 404 |
| API and PDF | `GET` on the API gives 405; PDF starts with `%PDF`; PDF refused (400) for invalid, empty or unreadable data |
| Static files | CSS, JS, logo, background and font files exist |

## Browser flow checks (jsdom against the running server, real CSRF)

* JHS: typing 90/85/80 for English T1 shows 87, final 87, general average 87 PASSED.
* Typing `abc` highlights the input and lists the message; the PDF button is disabled.
* EX helper shows `EX = 79.00%`.
* Add subject and remove subject work.
* SHS Academic Grade 11: 3 elective dropdowns, grey cells for terms an elective does not run in; choosing Visual Arts switches that row to the 20/60/20 policy.
* A POST without the CSRF token is refused (403); the PDF download works with it.
