
"""Apprentice360 - Apprentice Dashboard Data Service."""

from datetime import date
from calendar import monthrange


class DashboardServiceError(Exception):
    """Raised when dashboard data cannot be retrieved."""


def get_current_leave_year(start_date, today=None):
    """Return the anniversary-based leave year identifier."""

    today = today or date.today()
    start_date = date.fromisoformat(str(start_date)[:10])

    anniversary = start_date.replace(year=today.year)

    if today < anniversary:
        return today.year - 1

    return today.year


def get_dashboard_data(supabase, user):
    """Retrieve dashboard data for the authenticated apprentice."""

    user_id = user.get("id")

    if not user_id:
        raise DashboardServiceError("User ID is missing.")

    try:
        profile_response = (
            supabase.table("apprentice_profiles")
            .select("*")
            .eq("user_id", user_id)
            .maybe_single()
            .execute()
        )

        profile = profile_response.data

        if not profile:
            raise DashboardServiceError(
                "No apprentice profile found."
            )

        profile_id = profile["id"]
        today = date.today()

        # Attendance for the current month
        month_start = today.replace(day=1)

        attendance_response = (
            supabase.table("attendance")
            .select(
                "attendance_date, status, check_in_at, "
                "check_out_at, working_minutes, late_minutes"
            )
            .eq("apprentice_profile_id", profile_id)
            .gte("attendance_date", month_start.isoformat())
            .lte("attendance_date", today.isoformat())
            .order("attendance_date", desc=True)
            .execute()
        )

        attendance = attendance_response.data or []

        present = sum(
            1 for row in attendance
            if row.get("status") == "present"
        )

        half_days = sum(
            1 for row in attendance
            if row.get("status") == "half_day"
        )

        absent = sum(
            1 for row in attendance
            if row.get("status") == "absent"
        )

        counted = present + half_days + absent

        attendance_percentage = (
            round((present + half_days * 0.5) / counted * 100, 2)
            if counted else 0
        )

        # Today's attendance
        today_record = next(
            (
                row for row in attendance
                if row.get("attendance_date") == today.isoformat()
            ),
            None,
        )

        # Anniversary-based leave balances
        leave_year = get_current_leave_year(
            profile["apprenticeship_start_date"],
            today,
        )

        balance_response = (
            supabase.table("leave_balances")
            .select("*")
            .eq("apprentice_profile_id", profile_id)
            .eq("leave_year", leave_year)
            .execute()
        )

        balances = balance_response.data or []

        # Recent leave applications
        leave_response = (
            supabase.table("leave_applications")
            .select(
                "id, leave_type, start_date, end_date, "
                "total_days, status, submitted_at"
            )
            .eq("apprentice_profile_id", profile_id)
            .order("submitted_at", desc=True)
            .limit(5)
            .execute()
        )

        leaves = leave_response.data or []
        # print("DASHBOARD LEAVES:", leaves)
        # print("DASHBOARD ATTENDANCE:", attendance)
        return {
            "profile": profile,
            "attendance": attendance,
            "today_attendance": today_record,
            "attendance_percentage": attendance_percentage,
            "present_days": present,
            "half_days": half_days,
            "absent_days": absent,
            "balances": balances,
            "leave_year": leave_year,
            "leaves": leaves,
        }

    except DashboardServiceError:
        raise

    except Exception as exc:
        raise DashboardServiceError(
            f"Unable to load dashboard: {exc}"
        ) from exc
