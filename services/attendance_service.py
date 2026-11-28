
"""Attendance data services for Apprentice360."""


def get_apprentice_attendance(
    supabase,
    user_id,
    start_date=None,
    end_date=None
):
    """Retrieve attendance records for the logged-in apprentice."""

    if not user_id:
        raise ValueError("User ID is required.")

    # Find apprentice profile
    profile_result = (
        supabase.table("apprentice_profiles")
        .select("id")
        .eq("user_id", user_id)
        .maybe_single()
        .execute()
    )

    profile = profile_result.data

    if not profile:
        return []

    profile_id = profile["id"]

    # Retrieve attendance records using actual database column names
    query = (
        supabase.table("attendance")
        .select(
            "id, attendance_date, check_in_at, check_out_at, "
            "status, late_minutes, early_departure_minutes, "
            "working_minutes, remarks, source"
        )
        .eq("apprentice_profile_id", profile_id)
        .order("attendance_date", desc=True)
    )

    if start_date:
        query = query.gte("attendance_date", str(start_date))

    if end_date:
        query = query.lte("attendance_date", str(end_date))

    result = query.execute()

    return result.data or []


def get_attendance_summary(records):
    """Calculate attendance statistics."""

    summary = {
        "present": 0,
        "absent": 0,
        "half_day": 0,
        "leave": 0,
        "holiday": 0,
        "weekend": 0,
        "working_minutes": 0,
        "late_minutes": 0,
    }

    for record in records:
        status = record.get("status")

        if status in (
            "present", "absent", "half_day",
            "leave", "holiday", "weekend"
        ):
            summary[status] += 1

        summary["working_minutes"] += (
            record.get("working_minutes") or 0
        )

        summary["late_minutes"] += (
            record.get("late_minutes") or 0
        )

    counted_days = (
        summary["present"]
        + summary["absent"]
        + summary["half_day"]
    )

    effective_present = (
        summary["present"] + summary["half_day"] * 0.5
    )

    summary["attendance_percentage"] = (
        round(effective_present / counted_days * 100, 2)
        if counted_days else 0.0
    )

    return summary
