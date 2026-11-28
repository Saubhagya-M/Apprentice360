from __future__ import annotations

from datetime import date
from typing import Any


def _fetch_rows(supabase, table: str, columns: str = "*") -> list[dict[str, Any]]:
    """Fetch rows using the current authenticated Supabase session."""
    response = supabase.table(table).select(columns).execute()
    return response.data or []


def get_apprentice_report_data(supabase) -> dict[str, Any]:
    """Return apprentice and department data for HR reporting."""
    profiles = _fetch_rows(
        supabase,
        "apprentice_profiles",
        "id,user_id,apprentice_code,full_name,department_id,profile_status,"
        "apprenticeship_start_date,apprenticeship_end_date",
    )
    users = _fetch_rows(supabase, "users", "id,username,role,is_active")
    departments = _fetch_rows(
        supabase, "departments", "id,department_code,department_name,is_active"
    )

    users_by_id = {row["id"]: row for row in users}
    departments_by_id = {row["id"]: row for row in departments}

    enriched = []
    for profile in profiles:
        account = users_by_id.get(profile.get("user_id"), {})
        department = departments_by_id.get(profile.get("department_id"), {})
        enriched.append({
            **profile,
            "username": account.get("username"),
            "account_is_active": account.get("is_active"),
            "department_name": department.get("department_name", "Unassigned"),
        })

    return {"profiles": enriched, "departments": departments}


def get_attendance_report_data(
    supabase, start_date: date | None = None, end_date: date | None = None
) -> list[dict[str, Any]]:
    """Return attendance records, optionally restricted to an inclusive date range."""
    query = supabase.table("attendance").select(
        "id,apprentice_profile_id,attendance_date,status,late_minutes,"
        "early_departure_minutes,working_minutes,check_in_at,check_out_at"
    )
    if start_date:
        query = query.gte("attendance_date", start_date.isoformat())
    if end_date:
        query = query.lte("attendance_date", end_date.isoformat())
    response = query.order("attendance_date", desc=True).execute()
    return response.data or []


def get_leave_report_data(supabase) -> list[dict[str, Any]]:
    """Return leave applications for summary and status reporting."""
    return _fetch_rows(
        supabase,
        "leave_applications",
        "id,apprentice_profile_id,leave_type,start_date,end_date,total_days,"
        "status,submitted_at,reviewed_at",
    )


def get_document_report_data(supabase) -> list[dict[str, Any]]:
    """Return document metadata only; never expose private storage paths."""
    return _fetch_rows(
        supabase,
        "documents",
        "id,owner_user_id,document_type,original_filename,file_size,mime_type,"
        "status,verification_status,uploaded_at,verified_at",
    )


def build_report_summary(
    profiles: list[dict[str, Any]],
    departments: list[dict[str, Any]],
    attendance: list[dict[str, Any]],
    leave_applications: list[dict[str, Any]],
    documents: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build basic report metrics from already-fetched rows."""
    active_profiles = sum(
        1 for row in profiles if str(row.get("profile_status", "")).lower() == "active"
    )
    inactive_profiles = len(profiles) - active_profiles

    attendance_status = [
        str(row.get("status", "")).lower() for row in attendance
    ]
    present = sum(1 for status in attendance_status if status == "present")
    absent = sum(1 for status in attendance_status if status == "absent")
    half_day = sum(1 for status in attendance_status if status == "half_day")
    attendance_denominator = present + absent + half_day
    attendance_rate = (
        (present + 0.5 * half_day) / attendance_denominator * 100
        if attendance_denominator else 0.0
    )

    leave_statuses = [str(row.get("status", "")).lower() for row in leave_applications]
    document_statuses = [
        str(row.get("verification_status", "")).lower() for row in documents
    ]

    return {
        "total_apprentices": len(profiles),
        "active_apprentices": active_profiles,
        "inactive_apprentices": inactive_profiles,
        "total_departments": len(departments),
        "attendance_records": len(attendance),
        "present_records": present,
        "absent_records": absent,
        "half_day_records": half_day,
        "attendance_rate": attendance_rate,
        "leave_applications": len(leave_applications),
        "pending_leaves": sum(1 for status in leave_statuses if status == "pending"),
        "approved_leaves": sum(1 for status in leave_statuses if status == "approved"),
        "rejected_leaves": sum(1 for status in leave_statuses if status == "rejected"),
        "documents": len(documents),
        "verified_documents": sum(1 for status in document_statuses if status == "verified"),
        "rejected_documents": sum(1 for status in document_statuses if status == "rejected"),
        "pending_documents": sum(1 for status in document_statuses if status in {"pending", "submitted"}),
    }
