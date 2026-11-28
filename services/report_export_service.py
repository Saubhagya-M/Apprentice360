from __future__ import annotations

from io import BytesIO
from datetime import datetime
from zoneinfo import ZoneInfo
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


def _write_sheet(workbook: Workbook, title: str, rows: list[dict[str, Any]]) -> None:
    worksheet = workbook.create_sheet(title=title)

    if not rows:
        worksheet.append(["No records available"])
        return

    # Use a stable union of keys so every row has the same column order.
    headers: list[str] = []
    for row in rows:
        for key in row.keys():
            if key not in headers:
                headers.append(key)

    worksheet.append(headers)
    for row in rows:
        worksheet.append([_cell_value(row.get(header)) for header in headers])

    for cell in worksheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="24476B")
        cell.alignment = Alignment(horizontal="center", vertical="center")

    worksheet.freeze_panes = "A2"
    worksheet.auto_filter.ref = worksheet.dimensions

    for column_cells in worksheet.columns:
        max_length = max(
            (len(str(cell.value)) if cell.value is not None else 0)
            for cell in column_cells
        )
        worksheet.column_dimensions[get_column_letter(column_cells[0].column)].width = min(
            max(max_length + 2, 12), 40
        )


def _cell_value(value: Any) -> Any:
    """Convert timestamps to India time and nested values to safe text."""
    if value is None:
        return ""
    if isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if parsed.tzinfo is not None:
                return parsed.astimezone(ZoneInfo("Asia/Kolkata")).strftime("%d-%b-%Y %I:%M:%S %p IST")
        except ValueError:
            pass
        return value
    if isinstance(value, (int, float, bool)):
        return value
    return str(value)


def _add_apprentice_names(
    rows: list[dict[str, Any]], profiles: list[dict[str, Any]], key: str
) -> list[dict[str, Any]]:
    profile_lookup = {
        row.get("id"): {
            "apprentice_name": row.get("full_name", "Unknown"),
            "apprentice_code": row.get("apprentice_code", ""),
        }
        for row in profiles
    }
    enriched = []
    for row in rows:
        person = profile_lookup.get(row.get(key), {})
        enriched.append({**row, **person})
    return enriched


def create_hr_excel_report(
    profiles: list[dict[str, Any]],
    attendance: list[dict[str, Any]],
    leave_applications: list[dict[str, Any]],
    documents: list[dict[str, Any]],
    summary: dict[str, Any],
) -> bytes:
    """Create an HR workbook. Private document storage paths are never included."""
    workbook = Workbook()
    summary_sheet = workbook.active
    summary_sheet.title = "Summary"

    summary_sheet.append(["Apprentice360 - HR Report"])
    summary_sheet["A1"].font = Font(bold=True, size=16, color="FFFFFF")
    summary_sheet["A1"].fill = PatternFill("solid", fgColor="17365D")
    summary_sheet.append(["Metric", "Value"])

    for cell in summary_sheet[2]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="24476B")

    for key, value in summary.items():
        if key == "attendance_rate":
            summary_sheet.append([key.replace("_", " ").title(), float(value) / 100])
            summary_sheet.cell(summary_sheet.max_row, 2).number_format = "0.0%"
        else:
            summary_sheet.append([key.replace("_", " ").title(), value])

    summary_sheet.column_dimensions["A"].width = 32
    summary_sheet.column_dimensions["B"].width = 22
    summary_sheet.freeze_panes = "A3"

    attendance_with_names = _add_apprentice_names(
        attendance, profiles, "apprentice_profile_id"
    )
    leave_with_names = _add_apprentice_names(
        leave_applications, profiles, "apprentice_profile_id"
    )
    _write_sheet(workbook, "Apprentices", profiles)
    _write_sheet(workbook, "Attendance", attendance_with_names)
    _write_sheet(workbook, "Leave Applications", leave_with_names)

    # Explicitly whitelist document metadata; never export storage_path or stored_filename.
    safe_document_fields = {
        "id", "owner_user_id", "document_type", "original_filename",
        "file_size", "mime_type", "status", "verification_status",
        "uploaded_at", "verified_at",
    }
    user_lookup = {
        row.get("user_id"): {
            "apprentice_name": row.get("full_name", "Unknown"),
            "apprentice_code": row.get("apprentice_code", ""),
        }
        for row in profiles
    }
    safe_documents = []
    for row in documents:
        person = user_lookup.get(row.get("owner_user_id"), {})
        safe_documents.append({
            **{key: value for key, value in row.items() if key in safe_document_fields},
            **person,
        })
    _write_sheet(workbook, "Documents", safe_documents)

    output = BytesIO()
    workbook.save(output)
    return output.getvalue()
