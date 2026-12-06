"""PdfReport: builds the printable grades report with ReportLab."""
from io import BytesIO
from xml.sax.saxutils import escape

from .catalog import TRACKS

NAVY = "#0a1d3a"
INK = "#14213d"
SOFT = "#e8edf6"
GOLD = "#b8860b"


class PdfReport:
    """Turns a GradeBook and its computed result into PDF bytes."""

    def __init__(self, book, result, logo_path, generated_at):
        self._book = book
        self._result = result
        self._logo_path = logo_path
        self._generated_at = generated_at

    # ----- helpers -----
    @staticmethod
    def _cell(value):
        return "-" if value is None else str(value)

    def _title(self):
        book = self._book
        if book.level == "jhs":
            return "Junior High School"
        track = TRACKS.get(book.track, book.track)
        return f"Senior High School, {track}, Grade {book.grade_level}"

    def build(self):
        # Imported here so the rest of the site still runs if ReportLab is
        # missing; only the PDF button would report the problem.
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_CENTER
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import mm
        from reportlab.platypus import (Image, Paragraph, SimpleDocTemplate,
                                        Spacer, Table, TableStyle)

        navy, ink, soft = colors.HexColor(NAVY), colors.HexColor(INK), colors.HexColor(SOFT)
        base = getSampleStyleSheet()["Normal"]
        small = ParagraphStyle("small", parent=base, fontSize=8.5, leading=11, textColor=ink)
        body = ParagraphStyle("body", parent=base, fontSize=10, leading=13, textColor=ink)
        head = ParagraphStyle("head", parent=base, fontName="Helvetica-Bold", fontSize=15,
                              leading=18, textColor=navy, alignment=TA_CENTER)
        sub = ParagraphStyle("sub", parent=base, fontSize=10, leading=13,
                             textColor=ink, alignment=TA_CENTER)
        big = ParagraphStyle("big", parent=base, fontName="Helvetica-Bold", fontSize=24,
                             leading=28, textColor=navy)
        stat = ParagraphStyle("stat", parent=base, fontSize=10, leading=28, textColor=ink)

        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm,
            topMargin=14 * mm, bottomMargin=18 * mm,
            title="Student Grades Report", author="Don Andres Soriano National High School",
        )

        story = []
        header_text = [
            Paragraph("DON ANDRES SORIANO NATIONAL HIGH SCHOOL", head),
            Paragraph("Student Grades Computation System", sub),
            Paragraph(escape(self._title()), sub),
        ]
        try:
            logo = Image(self._logo_path, width=22 * mm, height=22 * mm)
            header = Table([[logo, header_text]], colWidths=[26 * mm, None])
            header.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
            story.append(header)
        except Exception:  # missing logo should never block the report
            story.extend(header_text)
        story.append(Spacer(1, 5 * mm))

        student = self._book.student
        info = Table(
            [[Paragraph(f"<b>Student:</b> {escape(student.name) or '________________'}", body),
              Paragraph(f"<b>Section:</b> {escape(student.section) or '__________'}", body)],
             [Paragraph(f"<b>Mode:</b> {escape(self._book.transmuter.label)}", body),
              Paragraph(f"<b>Generated:</b> {escape(self._generated_at)}", body)]],
            colWidths=[None, 88 * mm],
        )
        info.setStyle(TableStyle([("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
        story.append(info)
        story.append(Spacer(1, 4 * mm))

        # ----- grades table -----
        data = [["Learning Areas", "T1", "T2", "T3", "Final", "Weights"]]
        styles = [
            ("BACKGROUND", (0, 0), (-1, 0), navy),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("ALIGN", (1, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#9aa6bd")),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]

        def weights_text(w):
            parts = [f"WW {w['WW']}", f"PT {w['PT']}"]
            if w["EX"]:
                parts.append(f"EX {w['EX']}")
            return " / ".join(parts)

        def term_cells(grades, active):
            return [self._cell(g) if on else "n/a" for g, on in zip(grades, active)]

        seen_groups = set()
        for row in self._result["rows"]:
            group = row["group"]
            if group and group not in seen_groups:
                seen_groups.add(group)
                g = self._result["groups"][group]
                data.append([group] + term_cells(g["term_grades"], [True] * 3)
                            + [self._cell(g["final"]), ""])
                styles.append(("BACKGROUND", (0, len(data) - 1), (-1, len(data) - 1), soft))
                styles.append(("FONTNAME", (0, len(data) - 1), (-1, len(data) - 1), "Helvetica-Bold"))
            name = ("    " if group else "") + row["name"]
            data.append([name] + term_cells(row["term_grades"], row["active_terms"])
                        + [self._cell(row["final"]), weights_text(row["weights"])])

        table = Table(data, colWidths=[70 * mm, 16 * mm, 16 * mm, 16 * mm, 18 * mm, None],
                      repeatRows=1)
        table.setStyle(TableStyle(styles))
        story.append(table)
        story.append(Spacer(1, 5 * mm))

        # ----- general average -----
        general = self._result["general"]
        average = self._cell(general["average"])
        status = general["status"] if general["status"] != "EMPTY" else "-"
        summary = Table(
            [[Paragraph("<b>GENERAL AVERAGE</b>", body), Paragraph("<b>STATUS</b>", body)],
             [Paragraph(escape(average), big),
              Paragraph(f'<font size="16"><b>{escape(status)}</b></font>  '
                        f'{escape(general["descriptor"])}', stat)]],
            colWidths=[60 * mm, None],
        )
        summary.setStyle(TableStyle([
            ("BOX", (0, 0), (-1, -1), 0.8, navy),
            ("BACKGROUND", (0, 0), (-1, 0), soft),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(summary)
        story.append(Spacer(1, 3 * mm))
        story.append(Paragraph(escape(general["note"]), small))
        story.append(Spacer(1, 2 * mm))
        story.append(Paragraph(
            "Grades follow DepEd Order 015, s. 2026. Passing grade: 75. WW is Written or "
            "Oral Works, PT is Product or Performance Tasks, EX is Examinations. "
            "This report is a computation aid, not an official school form.", small))

        def footer(canvas, doc_):
            canvas.saveState()
            canvas.setFont("Helvetica", 7.5)
            canvas.setFillColor(colors.HexColor("#5b6783"))
            canvas.drawString(16 * mm, 10 * mm,
                              "EST. 2026  Developed by r0m3m4numEra1s")
            canvas.drawRightString(A4[0] - 16 * mm, 10 * mm, f"Page {doc_.page}")
            canvas.restoreState()

        doc.build(story, onFirstPage=footer, onLaterPages=footer)
        return buffer.getvalue()
