# Don Andres Soriano National High School: Student Grades Computation System

**P ELEC 1 Final Project, Option B (Student Grade Computation System)**
Python + Django. No database, no login, no external services.

| Item | Detail |
|---|---|
| Project title | Don Andres Soriano National High School Student Grades Computation System |
| Group members | Jerome Barnido, Hilary Janz Ladao, Amir Josias Leswe, Maria Angelita Madarang, Precious Yeasha Ycot |
| Python version | 3.12, 3.13 or 3.14 |
| Django version | 5.2 LTS (`>=5.2.8,<5.3`) |
| Extra package | ReportLab (only for the PDF button) |

## What it does

Students pick their level, type their Written or Oral Works (WW), Product or
Performance Tasks (PT) and Examinations (EX) percentage scores, and the system
shows the term grades, final grade per learning area, the general average and a
PASSED / FAILED remark (passing grade **75**). A PDF report can be downloaded.

* **Junior High School**: one page for all of Grades 7 to 10, because the
  computation is the same.
* **Senior High School**: pick Academic or Tech Pro, then Grade 11 or 12.
  Core subjects are listed, and electives come from a dropdown grouped by
  DepEd cluster. Academic electives run for one term each (grey cells); the
  TechPro elective runs all three terms.
* Weights follow **DepEd Order 015, s. 2026** (3 terms, WW / PT / EX).
* Term grades use the **adjusted transmutation table for SY 2026 to 2027**
  (initial 70 becomes 75). A "Zero based" mode (SY 2027 to 2028) is included.
* The **EX helper** combines Summative Test 1 (30%), Summative Test 2 (30%) and
  the Term Exam (40%) into one EX percentage.

## Grading policies (two or more, as the guide requires)

| Policy class | WW | PT | EX | Used for |
|---|---|---|---|---|
| `RegularCalculator` | 20 | 50 | 30 | English, Filipino, Math, Science, AP, Values Education, SHS core, academic electives |
| `SkillsCalculator` | 20 | 60 | 20 | MAPEH parts, TLE, Arts and Sports/Health electives |
| `TechProCalculator` | 15 | 65 | 20 | TechPro electives |
| `FieldExposureCalculator` | 15 | 70 | 15 | Field exposure |
| `ResearchCalculator` | 40 | 60 | none | Research, Design and Innovation |
| `ImmersionCalculator` | 20 | 80 | none | Work Immersion |

## Setup (Windows Command Prompt)

```bat
cd Don_Andres_Soriano_National_High_School
py -3.12 -m venv venv
venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python manage.py check
python manage.py runserver
```

macOS / Linux:

```bash
cd Don_Andres_Soriano_National_High_School
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
python manage.py runserver
```

Open http://127.0.0.1:8000/ . Stop the server with `Ctrl+C`.
No `migrate` is needed because nothing is stored.

Run the automated tests: `python manage.py test`

## Main workflow (request to result)

1. The browser opens a page (`views.jhs` or `views.shs_workspace`). The view
   asks `catalog.build_layout()` for the starting rows and renders
   `workspace.html`.
2. The student types scores. `static/js/app.js` sends them as JSON to
   `POST /api/compute/` (with the CSRF token).
3. `views.compute` calls `evaluate_payload()`, which builds a `GradeBook` of
   `Subject` objects. Each `Subject` owns a calculator object
   (`RegularCalculator`, `SkillsCalculator`, and so on) and calls
   `calculate_grade()`.
4. Bad scores raise `ScoreError`. The subject records it, the API returns a
   readable message, and the page highlights the input box.
5. `POST /report/` recomputes everything on the server and returns the PDF
   built by `PdfReport`. It refuses to build a PDF while any score is invalid.

## Folder map

```
config/                 Django project settings and root URLs
gradescalc/
  grading/              ALL business rules (pure Python OOP, no Django imports)
    exceptions.py       GradeError, ScoreError, ConfigurationError
    assessments.py      Assessment, ExaminationScore
    transmutation.py    Transmuter, AdjustedTransmuter, ZeroBasedTransmuter
    calculators.py      GradeCalculator + child policy classes
    subjects.py         TermResult, Subject, SubjectGroup
    gradebook.py        Student, GradeBook, evaluate_payload()
    catalog.py          Subject lists and electives (data only)
    pdf_report.py       PdfReport
  views.py urls.py      Request handling only
  templates/gradescalc/ HTML pages
  static/css js image fonts
  tests.py              24 automated tests
docs/                   UML, OOP mapping, test report, contribution record
```

## Fonts

The design uses **Gotham, Bebas Neue and Montserrat**.
Bebas Neue and Montserrat are bundled in `static/fonts/` so the app works
offline. Gotham is a licensed font, so it is not included: if Gotham is
installed on the computer it is used automatically, otherwise Montserrat
(the closest free match) is shown. To embed your own licensed Gotham files,
see the comment at the top of `static/css/main.css`.

## Known limitations

* Nothing is saved. Refreshing the page clears typed scores (documented
  limitation; no database is required by the project guide).
* The general average is a simple average of final grades. DepEd says Senior
  High will use subject units in a separate issuance.
* Elective names inside each cluster follow the DepEd cluster structure but
  may differ per school. Use **Add subject** for anything missing.
* Grade 12 uses the Grade 11 template. Grade 12 learners in SY 2026 to 2027
  are still on the old SHS curriculum, so edit subjects as needed.
* All data is fictional or sample data. This is a computation aid, not an
  official school form.
