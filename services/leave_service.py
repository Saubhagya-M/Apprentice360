
"""
Apprentice360 - Leave Management Service

Handles:
- Apprentice profile lookup
- Leave duration calculation
- Leave application submission
- Leave application history
- Pending leave cancellation
- Leave balance retrieval

All database operations use the authenticated Supabase client.
RLS policies are enforced by Supabase.
"""

from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any


class LeaveServiceError(Exception):
    """Raised when a leave management operation fails."""


VALID_SESSIONS = {"full_day", "first_half", "second_half"}


def calculate_leave_days(
    start_date: date,
    end_date: date,
    start_session: str = "full_day",
    end_session: str = "full_day",
) -> Decimal:
    """
    Calculate leave duration.

    Examples:
        One full day                 = 1.0
        One first-half session       = 0.5
        One second-half session      = 0.5
        First half through second    = 1.0
        Two full days                = 2.0
        Three days, half at each end = 2.0
    """

    if not isinstance(start_date, date) or not isinstance(end_date, date):
        raise LeaveServiceError("Please provide valid start and end dates.")

    if end_date < start_date:
        raise LeaveServiceError("End date cannot be before start date.")

    if start_session not in VALID_SESSIONS:
        raise LeaveServiceError("Invalid starting leave session.")

    if end_session not in VALID_SESSIONS:
        raise LeaveServiceError("Invalid ending leave session.")

    # Special validation when leave starts and ends on the same date.
    if start_date == end_date:
        valid_same_day_combinations = {
            ("full_day", "full_day"): Decimal("1.0"),
            ("first_half", "first_half"): Decimal("0.5"),
            ("first_half", "second_half"): Decimal("1.0"),
            ("second_half", "second_half"): Decimal("0.5"),
        }

        result = valid_same_day_combinations.get(
            (start_session, end_session)
        )

        if result is None:
            raise LeaveServiceError(
                "Invalid half-day session combination for a single date."
            )

        return result

    total_days = Decimal((end_date - start_date).days + 1)

    # Starting in the second half means the first half is not leave.
    if start_session == "second_half":
        total_days -= Decimal("0.5")

    # Ending in the first half means the second half is not leave.
    if end_session == "first_half":
        total_days -= Decimal("0.5")

    if total_days <= 0:
        raise LeaveServiceError("Calculated leave duration must be positive.")

    return total_days


def get_apprentice_profile(
    supabase: Any,
    user_id: str,
) -> dict:
    """Get the apprentice profile associated with an Auth user."""

    if not user_id:
        raise LeaveServiceError("User ID is required.")

    try:
        response = (
            supabase.table("apprentice_profiles")
            .select("id, user_id, full_name, apprentice_code, department_id")
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )

        profiles = response.data or []

        if not profiles:
            raise LeaveServiceError(
                "No apprentice profile was found for this account."
            )

        return profiles[0]

    except LeaveServiceError:
        raise
    except Exception as exc:
        raise LeaveServiceError(
            f"Unable to retrieve apprentice profile: {exc}"
        ) from exc



def submit_leave_application(
    supabase: Any,
    user_id: str,
    leave_type: str,
    start_date: date,
    end_date: date,
    reason: str,
    start_session: str = "full_day",
    end_session: str = "full_day",
    contact_number: str | None = None,
) -> dict:
    """Submit a new leave application for the logged-in apprentice."""

    # 1. Validate leave type
    if not leave_type or not leave_type.strip():
        raise LeaveServiceError("Please select a leave type.")

    # 2. Normalize leave type to match Supabase constraints
    leave_type_mapping = {
        "casual": "casual",
        "casual leave": "casual",
        "medical": "medical",
        "medical leave": "medical",
    }

    normalized_leave_type = leave_type_mapping.get(
        leave_type.strip().lower()
    )

    if not normalized_leave_type:
        raise LeaveServiceError(
            "Invalid leave type. Select Casual Leave or Medical Leave."
        )

    # 3. Validate reason
    if not reason or not reason.strip():
        raise LeaveServiceError("Please provide a reason for leave.")

    # 4. Calculate leave duration
    total_days = calculate_leave_days(
        start_date=start_date,
        end_date=end_date,
        start_session=start_session,
        end_session=end_session,
    )

    # 5. Retrieve apprentice profile
    profile = get_apprentice_profile(supabase, user_id)

    # 6. Prepare database payload
    payload = {
        "apprentice_profile_id": profile["id"],
        "leave_type": normalized_leave_type,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "start_session": start_session,
        "end_session": end_session,
        "total_days": float(total_days),
        "reason": reason.strip(),
        "contact_number": (
            contact_number.strip() if contact_number else None
        ),
        "status": "pending",
    }

    # 7. Insert application into Supabase
    try:
        response = (
            supabase.table("leave_applications")
            .insert(payload)
            .execute()
        )

        if not response.data:
            raise LeaveServiceError(
                "Leave application was not saved."
            )

        return response.data[0]

    except LeaveServiceError:
        raise

    except Exception as exc:
        raise LeaveServiceError(
            f"Unable to submit leave application: {exc}"
        ) from exc


def get_leave_history(
    supabase: Any,
    user_id: str,
) -> list[dict]:
    """Retrieve leave applications belonging to the logged-in apprentice."""

    profile = get_apprentice_profile(supabase, user_id)

    try:
        response = (
            supabase.table("leave_applications")
            .select("*")
            .eq("apprentice_profile_id", profile["id"])
            .order("submitted_at", desc=True)
            .execute()
        )

        return response.data or []

    except Exception as exc:
        raise LeaveServiceError(
            f"Unable to retrieve leave history: {exc}"
        ) from exc


def cancel_pending_leave_application(
    supabase: Any,
    user_id: str,
    leave_application_id: int,
) -> dict:
    """
    Cancel a pending application belonging to the logged-in apprentice.

    Only status and cancelled_at are changed by this function.
    The database RLS policy must authorize the update.
    """

    if not leave_application_id:
        raise LeaveServiceError("Leave application ID is required.")

    profile = get_apprentice_profile(supabase, user_id)

    cancellation_time = datetime.now(timezone.utc).isoformat()

    try:
        response = (
            supabase.table("leave_applications")
            .update({
                "status": "cancelled",
                "cancelled_at": cancellation_time,
            })
            .eq("id", leave_application_id)
            .eq("apprentice_profile_id", profile["id"])
            .eq("status", "pending")
            .execute()
        )

        if not response.data:
            raise LeaveServiceError(
                "Application could not be cancelled. "
                "It may not exist, may not belong to you, "
                "or may no longer be pending."
            )

        return response.data[0]

    except LeaveServiceError:
        raise
    except Exception as exc:
        raise LeaveServiceError(
            f"Unable to cancel leave application: {exc}"
        ) from exc


def get_leave_balances(
    supabase: Any,
    user_id: str,
    leave_year: int | None = None,
) -> list[dict]:
    """Retrieve the apprentice's leave balances for a given year."""

    profile = get_apprentice_profile(supabase, user_id)

    if leave_year is None:
        leave_year = date.today().year

    try:
        response = (
            supabase.table("leave_balances")
            .select("*")
            .eq("apprentice_profile_id", profile["id"])
            .eq("leave_year", leave_year)
            .order("leave_type")
            .execute()
        )

        return response.data or []

    except Exception as exc:
        raise LeaveServiceError(
            f"Unable to retrieve leave balances: {exc}"
        ) from exc
