"""Django views. They only read the request, call the grading classes, and
return a page, JSON or PDF. All grade rules live in gradescalc/grading/."""
import json
from pathlib import Path

from django.http import (Http404, HttpResponse, HttpResponseBadRequest,
                         JsonResponse)
from django.shortcuts import render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .grading.calculators import policy_catalog
from .grading.catalog import (GRADE_LEVELS, TRACKS, build_layout,
                              elective_options)
from .grading.exceptions import GradeError
from .grading.gradebook import evaluate_payload
from .grading.pdf_report import PdfReport
from .grading.transmutation import transmuter_choices

LOGO_PATH = Path(__file__).resolve().parent / "static" / "image" / "logo.png"
MAX_BODY = 200_000  # bytes; far above what a real grade sheet needs


def home(request):
    return render(request, "gradescalc/home.html")


def _picker(request, *, prompt, options, crumbs):
    return render(request, "gradescalc/picker.html",
                  {"prompt": prompt, "options": options, "crumbs": crumbs})


def shs_track(request):
    options = [
        {"label": "Academic", "url": reverse("gradescalc:shs_grade", args=["acad"])},
        {"label": "Tech Pro", "url": reverse("gradescalc:shs_grade", args=["techpro"])},
    ]
    crumbs = [{"label": "Home", "url": reverse("gradescalc:home")}, {"label": "SHS"}]
    return _picker(request, prompt="What is your track Andresian?",
                   options=options, crumbs=crumbs)


def _check_track(track):
    if track not in TRACKS:
        raise Http404("Unknown track.")


def shs_grade(request, track):
    _check_track(track)
    options = [
        {"label": f"Grade {g}", "url": reverse("gradescalc:shs_workspace", args=[track, g])}
        for g in GRADE_LEVELS
    ]
    crumbs = [
        {"label": "Home", "url": reverse("gradescalc:home")},
        {"label": "SHS", "url": reverse("gradescalc:shs_track")},
        {"label": TRACKS[track]},
    ]
    return _picker(request, prompt="What is your grade level Andresian?",
                   options=options, crumbs=crumbs)


def _workspace(request, *, level, track="", grade=None, title, chips, crumbs):
    context = {
        "level": level,
        "title": title,
        "chips": chips,
        "crumbs": crumbs,
        "page_class": "level-jhs" if level == "jhs" else "level-shs",
        "policies": policy_catalog(),
        "electives": elective_options(track) if level == "shs" else [],
        "modes": transmuter_choices(),
        "config": {
            "level": level,
            "track": track,
            "gradeLevel": grade,
            "layout": build_layout(level, track),
            "policies": policy_catalog(),
            "electives": elective_options(track) if level == "shs" else [],
            "modes": transmuter_choices(),
            "computeUrl": reverse("gradescalc:compute"),
            "reportUrl": reverse("gradescalc:report"),
        },
    }
    return render(request, "gradescalc/workspace.html", context)


def jhs(request):
    # Junior High has one computation for every grade level (7 to 10),
    # so there is no grade picker.
    crumbs = [{"label": "Home", "url": reverse("gradescalc:home")}, {"label": "JHS"}]
    return _workspace(request, level="jhs", title="Junior High School",
                      chips=[], crumbs=crumbs)


def shs_workspace(request, track, grade):
    _check_track(track)
    if grade not in GRADE_LEVELS:
        raise Http404("Unknown grade level.")
    crumbs = [
        {"label": "Home", "url": reverse("gradescalc:home")},
        {"label": "SHS", "url": reverse("gradescalc:shs_track")},
        {"label": TRACKS[track], "url": reverse("gradescalc:shs_grade", args=[track])},
        {"label": f"Grade {grade}"},
    ]
    chips = [{"label": TRACKS[track], "kind": "track"},
             {"label": f"Grade {grade}", "kind": "grade"}]
    return _workspace(request, level="shs", track=track, grade=grade,
                      title="Senior High School", chips=chips, crumbs=crumbs)


def _read_json(request):
    if len(request.body) > MAX_BODY:
        raise GradeError("That request is too large.")
    try:
        return json.loads(request.body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise GradeError("The request could not be read. Reload the page and try again.") from None


@require_POST
def compute(request):
    """Live computation. The browser sends scores; Python OOP classes do the math."""
    try:
        _, result = evaluate_payload(_read_json(request))
    except GradeError as exc:
        return JsonResponse({"error": str(exc)}, status=400)
    return JsonResponse(result)


@require_POST
def report(request):
    """Recompute on the server (never trust browser numbers) and return a PDF."""
    try:
        data = json.loads(request.POST.get("payload", ""))
    except ValueError:
        return HttpResponseBadRequest("The report data could not be read.")
    try:
        book, result = evaluate_payload(data)
    except GradeError as exc:
        return HttpResponseBadRequest(str(exc))
    if result["has_errors"]:
        return HttpResponseBadRequest("Fix the highlighted scores before generating the PDF.")
    if not result["has_grades"]:
        return HttpResponseBadRequest("Type at least one complete term before generating the PDF.")

    stamp = timezone.localtime().strftime("%B %d, %Y %I:%M %p")
    try:
        pdf = PdfReport(book, result, LOGO_PATH, stamp).build()
    except ImportError:
        return HttpResponse("ReportLab is not installed. Run: pip install -r requirements.txt",
                            status=500, content_type="text/plain")
    response = HttpResponse(pdf, content_type="application/pdf")
    response["Content-Disposition"] = 'attachment; filename="grades-report.pdf"'
    return response
