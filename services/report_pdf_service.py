from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo
from io import BytesIO
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


def _safe(value: Any) -> str:
    if value is None or value == "":
        return "—"
    if isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if parsed.tzinfo is not None:
                value = parsed.astimezone(ZoneInfo("Asia/Kolkata")).strftime(
                    "%d-%b-%Y %I:%M:%S %p IST"
                )
        except ValueError:
            pass
    return escape(str(value))


def _make_table(headers: list[str], rows: list[list[Any]], widths=None):
    data = [[Paragraph(f"<b>{_safe(item)}</b>", _TABLE_HEADER) for item in headers]]
    for row in rows:
        data.append([Paragraph(_safe(item), _TABLE_CELL) for item in row])

    table = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#24476B")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F3F6FA")]),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return table


_STYLES = getSampleStyleSheet()
_TABLE_HEADER = ParagraphStyle(
    "ReportTableHeader", parent=_STYLES["BodyText"], fontName="Helvetica-Bold",
    fontSize=7, leading=9, textColor=colors.white,
)
_TABLE_CELL = ParagraphStyle(
    "ReportTableCell", parent=_STYLES["BodyText"], fontName="Helvetica",
    fontSize=7, leading=9,
)
_TITLE = ParagraphStyle(
    "ReportTitle", parent=_STYLES["Title"], alignment=TA_CENTER,
    textColor=colors.HexColor("#17365D"), fontSize=19, leading=23,
)
_SECTION = ParagraphStyle(
    "ReportSection", parent=_STYLES["Heading2"],
    textColor=colors.HexColor("#24476B"), spaceBefore=10, spaceAfter=6,
)


def create_hr_pdf_report(
    profiles: list[dict[str, Any]],
    attendance: list[dict[str, Any]],
    leave_applications: list[dict[str, Any]],
    documents: list[dict[str, Any]],
    summary: dict[str, Any],
    start_date: Any = None,
    end_date: Any = None,
    logo_path: str | None = None,
) -> bytes:
    """Create a printable HR PDF. Private document storage paths are excluded."""
    output = BytesIO()
    doc = SimpleDocTemplate(
        output,
        pagesize=landscape(A4),
        rightMargin=12 * mm,
        leftMargin=12 * mm,
        topMargin=12 * mm,
        bottomMargin=14 * mm,
        title="Apprentice360 HR Report",
        author="Apprentice360",
    )
    story = []

    if logo_path:
        try:
            logo = Image(logo_path, width=22 * mm, height=22 * mm, kind="proportional")
            logo.hAlign = "CENTER"
            story.extend([logo, Spacer(1, 3 * mm)])
        except Exception:
            # A missing/invalid logo should not prevent the report from generating.
            pass

    story.append(Paragraph("Apprentice360", _TITLE))
    story.append(Paragraph("HR Reports &amp; Analytics", _STYLES["Heading2"]))
    date_range = f"Attendance period: {_safe(start_date)} to {_safe(end_date)}"
    story.append(Paragraph(date_range, _STYLES["BodyText"]))
    story.append(Paragraph(
        f"Generated: {datetime.now().astimezone().strftime('%d %b %Y, %I:%M %p %Z')}",
        _STYLES["BodyText"],
    ))
    story.append(Spacer(1, 5 * mm))

    story.append(Paragraph("Executive Summary", _SECTION))
    summary_rows = [
        [
            key.replace("_", " ").title(),
            f"{float(value):.1f}%" if key == "attendance_rate" else value,
        ]
        for key, value in summary.items()
    ]
    story.append(_make_table(["Metric", "Value"], summary_rows, widths=[85 * mm, 45 * mm]))

    story.append(Paragraph("Apprentice Overview", _SECTION))
    profile_lookup = {
        row.get("id"): {
            "name": row.get("full_name", "Unknown"),
            "code": row.get("apprentice_code", ""),
        }
        for row in profiles
    }
    user_lookup = {
        row.get("user_id"): {
            "name": row.get("full_name", "Unknown"),
            "code": row.get("apprentice_code", ""),
        }
        for row in profiles
    }
    profile_rows = [
        [
            row.get("apprentice_code"), row.get("full_name"),
            row.get("department_name"), row.get("profile_status"),
            row.get("apprenticeship_start_date"), row.get("apprenticeship_end_date"),
        ]
        for row in profiles
    ]
    story.append(_make_table(
        ["Apprentice ID", "Name", "Department", "Profile Status", "Start Date", "End Date"],
        profile_rows,
        widths=[43 * mm, 48 * mm, 48 * mm, 32 * mm, 32 * mm, 32 * mm],
    ))

    story.append(Paragraph("Attendance Summary", _SECTION))
    attendance_rows = [
        [
            attendance_row.get("attendance_date"),
            (
                f'{profile_lookup.get(attendance_row.get("apprentice_profile_id"), {}).get("name", "Unknown")} '
                f'({profile_lookup.get(attendance_row.get("apprentice_profile_id"), {}).get("code", "")})'
            ),
            attendance_row.get("status"),
            attendance_row.get("check_in_at"),
            attendance_row.get("check_out_at"),
            attendance_row.get("late_minutes"),
            attendance_row.get("working_minutes"),
        ]
        for attendance_row in attendance
    ]
    story.append(_make_table(
        ["Date", "Apprentice", "Status", "Check-in (IST)", "Check-out (IST)", "Late (min)", "Work (min)"],
        attendance_rows,
        widths=[27 * mm, 43 * mm, 22 * mm, 38 * mm, 38 * mm, 25 * mm, 25 * mm],
    ))

    story.append(Paragraph("Leave Applications", _SECTION))
    leave_rows = [
        [
            row.get("id"),
            (
                f'{profile_lookup.get(row.get("apprentice_profile_id"), {}).get("name", "Unknown")} '
                f'({profile_lookup.get(row.get("apprentice_profile_id"), {}).get("code", "")})'
            ),
            row.get("leave_type"),
            row.get("start_date"), row.get("end_date"), row.get("total_days"),
            row.get("status"),
        ]
        for row in leave_applications
    ]
    story.append(_make_table(
        ["Application ID", "Apprentice", "Type", "From", "To", "Days", "Status"],
        leave_rows,
        widths=[25 * mm, 45 * mm, 25 * mm, 30 * mm, 30 * mm, 18 * mm, 26 * mm],
    ))

    story.append(Paragraph("Document Verification", _SECTION))
    document_rows = [
        [
            row.get("id"),
            (
                f'{user_lookup.get(row.get("owner_user_id"), {}).get("name", "Unknown")} '
                f'({user_lookup.get(row.get("owner_user_id"), {}).get("code", "")})'
            ),
            row.get("document_type"),
            row.get("original_filename"), row.get("verification_status"),
            row.get("uploaded_at"), row.get("verified_at"),
        ]
        for row in documents
    ]
    story.append(_make_table(
        ["Document ID", "Apprentice", "Type", "Filename", "Verification", "Uploaded (IST)", "Verified (IST)"],
        document_rows,
        widths=[20 * mm, 43 * mm, 27 * mm, 48 * mm, 30 * mm, 38 * mm, 38 * mm],
    ))

    def add_page_number(canvas, document):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawRightString(
            landscape(A4)[0] - 12 * mm, 7 * mm,
            f"Apprentice360 | Page {document.page}",
        )
        canvas.restoreState()

    doc.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)
    return output.getvalue()
