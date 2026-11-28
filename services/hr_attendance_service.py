
"""HR attendance services for Apprentice360."""

from datetime import datetime, date, time
from zoneinfo import ZoneInfo


INDIA_TZ = ZoneInfo("Asia/Kolkata")

VALID_STATUSES = {
    "present",
    "absent",
    "half_day",
    "leave",
    "holiday",
    "weekend",
}


def get_all_apprentices(supabase):
    """Return apprentice profiles visible to an authenticated HR user."""

    result = (
        supabase.table("apprentice_profiles")
        .select(
            "id, apprentice_code, full_name, department_id"
        )
        .order("full_name")
        .execute()
    )

    return result.data or []


def get_attendance_for_date(supabase, attendance_date):
    """Retrieve attendance records for a particular date."""

    result = (
        supabase.table("attendance")
        .select(
            "id, apprentice_profile_id, attendance_date, "
            "check_in_at, check_out_at, status, late_minutes, "
            "early_departure_minutes, working_minutes, remarks"
        )
        .eq("attendance_date", str(attendance_date))
        .execute()
    )

    return result.data or []


def save_attendance(
    supabase,
    apprentice_profile_id,
    attendance_date,
    status,
    check_in=None,
    check_out=None,
    late_minutes=0,
    early_departure_minutes=0,
    remarks=None,
    marked_by_user_id=None,
):
    """
    Insert or update one apprentice's attendance for a date.

    The database unique constraint prevents duplicate date records.
    The upsert updates an existing record for the same apprentice/date.
    """

    if not apprentice_profile_id:
        raise ValueError("Apprentice profile ID is required.")

    if not isinstance(attendance_date, date):
        raise ValueError("A valid attendance date is required.")

    if status not in VALID_STATUSES:
        raise ValueError("Invalid attendance status.")

    if late_minutes < 0 or early_departure_minutes < 0:
        raise ValueError("Minute values cannot be negative.")

    check_in_at = None
    check_out_at = None
    working_minutes = 0

    if check_in:
        check_in_at = datetime.combine(
            attendance_date, check_in, tzinfo=INDIA_TZ
        )

    if check_out:
        check_out_at = datetime.combine(
            attendance_date, check_out, tzinfo=INDIA_TZ
        )

    if check_in_at and check_out_at:
        if check_out_at < check_in_at:
            raise ValueError("Check-out cannot be earlier than check-in.")

        working_minutes = int(
            (check_out_at - check_in_at).total_seconds() // 60
        )

    elif check_in_at or check_out_at:
        raise ValueError(
            "Please provide both check-in and check-out times, "
            "or leave both empty."
        )

    payload = {
        "apprentice_profile_id": apprentice_profile_id,
        "attendance_date": attendance_date.isoformat(),
        "check_in_at": (
            check_in_at.isoformat() if check_in_at else None
        ),
        "check_out_at": (
            check_out_at.isoformat() if check_out_at else None
        ),
        "status": status,
        "late_minutes": int(late_minutes),
        "early_departure_minutes": int(early_departure_minutes),
        "working_minutes": working_minutes,
        "remarks": remarks.strip() if remarks else None,
        "source": "web",
        "marked_by_user_id": marked_by_user_id,
    }

    result = (
        supabase.table("attendance")
        .upsert(
            payload,
            on_conflict="apprentice_profile_id,attendance_date",
        )
        .execute()
    )

    return result.data
