
"""
Apprentice360 - HR Leave Balance Service

Manages annual leave entitlements, carry-forward and adjustments.

Uses the authenticated Supabase client.
HR authorization is enforced through Supabase RLS.
"""

from typing import Any


class HRLeaveBalanceError(Exception):
    """Raised when a leave balance operation fails."""


VALID_LEAVE_TYPES = {"casual", "medical"}


def get_all_leave_balances(
    supabase: Any,
    leave_year: int,
) -> list[dict]:
    """Retrieve leave balances for all apprentices in a leave year."""

    try:
        response = (
            supabase.table("leave_balances")
            .select("*")
            .eq("leave_year", leave_year)
            .order("apprentice_profile_id")
            .execute()
        )

        return response.data or []

    except Exception as exc:
        raise HRLeaveBalanceError(
            f"Unable to retrieve leave balances: {exc}"
        ) from exc


def get_balance_apprentices(
    supabase: Any,
) -> list[dict]:
    """Retrieve apprentice profiles for HR balance management."""

    try:
        response = (
            supabase.table("apprentice_profiles")
            .select(
                "id, apprentice_code, full_name, "
                "apprenticeship_start_date, apprenticeship_end_date"
            )
            .order("full_name")
            .execute()
        )

        return response.data or []

    except Exception as exc:
        raise HRLeaveBalanceError(
            f"Unable to retrieve apprentice profiles: {exc}"
        ) from exc


def save_leave_balance(
    supabase: Any,
    apprentice_profile_id: int,
    leave_type: str,
    leave_year: int,
    entitled_days: float,
    carry_forward_days: float = 0,
    adjustment_days: float = 0,
) -> dict:
    """
    Create or update an apprentice's annual leave balance.

    The unique index prevents duplicate records for the same
    apprentice, leave type and leave year.
    """

    if not apprentice_profile_id:
        raise HRLeaveBalanceError(
            "Apprentice profile ID is required."
        )

    leave_type = leave_type.strip().lower()

    if leave_type not in VALID_LEAVE_TYPES:
        raise HRLeaveBalanceError(
            "Leave type must be casual or medical."
        )

    if leave_year < 2000 or leave_year > 2100:
        raise HRLeaveBalanceError("Invalid leave year.")

    if entitled_days < 0:
        raise HRLeaveBalanceError(
            "Entitlement cannot be negative."
        )

    if carry_forward_days < 0:
        raise HRLeaveBalanceError(
            "Carry-forward days cannot be negative."
        )

    payload = {
        "apprentice_profile_id": apprentice_profile_id,
        "leave_type": leave_type,
        "leave_year": leave_year,
        "entitled_days": entitled_days,
        "carry_forward_days": carry_forward_days,
        "adjustment_days": adjustment_days,
    }

    try:
        response = (
            supabase.table("leave_balances")
            .upsert(
                payload,
                on_conflict=(
                    "apprentice_profile_id,leave_type,leave_year"
                ),
            )
            .execute()
        )

        if not response.data:
            raise HRLeaveBalanceError(
                "Leave balance was not saved."
            )

        return response.data[0]

    except HRLeaveBalanceError:
        raise

    except Exception as exc:
        raise HRLeaveBalanceError(
            f"Unable to save leave balance: {exc}"
        ) from exc


def initialize_apprentice_leave_balances(
    supabase: Any,
    apprentice_profile_id: int,
    leave_year: int,
) -> list[dict]:
    """
    Initialize the standard entitlements.

    Casual Leave: 12 days
    Medical Leave: 20 days

    Existing records are not overwritten.
    """

    payload = [
        {
            "apprentice_profile_id": apprentice_profile_id,
            "leave_type": "casual",
            "leave_year": leave_year,
            "entitled_days": 12,
            "carry_forward_days": 0,
            "adjustment_days": 0,
        },
        {
            "apprentice_profile_id": apprentice_profile_id,
            "leave_type": "medical",
            "leave_year": leave_year,
            "entitled_days": 20,
            "carry_forward_days": 0,
            "adjustment_days": 0,
        },
    ]

    try:
        response = (
            supabase.table("leave_balances")
            .upsert(
                payload,
                on_conflict=(
                    "apprentice_profile_id,leave_type,leave_year"
                ),
                ignore_duplicates=True,
            )
            .execute()
        )

        return response.data or []

    except Exception as exc:
        raise HRLeaveBalanceError(
            f"Unable to initialize leave balances: {exc}"
        ) from exc
