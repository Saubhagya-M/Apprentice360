
"""
Apprentice360 - HR Leave Management Service

Handles:
- Retrieving leave applications
- Filtering applications by status
- Retrieving apprentice profile information
- Approving pending applications
- Rejecting pending applications

Uses the authenticated Supabase client.
HR authorization and transactional leave deductions
are enforced by the PostgreSQL RPC function.
"""

from typing import Any


class HRLeaveServiceError(Exception):
    """Raised when an HR leave operation fails."""


VALID_REVIEW_STATUSES = {"approved", "rejected"}


def get_all_leave_applications(
    supabase: Any,
    status: str = "all",
) -> list[dict]:
    """Retrieve leave applications visible to the HR user."""

    allowed_filters = {
        "all",
        "pending",
        "approved",
        "rejected",
        "cancelled",
    }

    if status not in allowed_filters:
        raise HRLeaveServiceError("Invalid application status filter.")

    try:
        query = (
            supabase.table("leave_applications")
            .select("*")
            .order("submitted_at", desc=True)
        )

        if status != "all":
            query = query.eq("status", status)

        response = query.execute()

        return response.data or []

    except Exception as exc:
        raise HRLeaveServiceError(
            f"Unable to retrieve leave applications: {exc}"
        ) from exc


def get_apprentice_details(
    supabase: Any,
    profile_ids: list[int],
) -> dict[int, dict]:
    """Retrieve apprentice details for supplied profile IDs."""

    if not profile_ids:
        return {}

    try:
        response = (
            supabase.table("apprentice_profiles")
            .select(
                "id, full_name, apprentice_code, department_id"
            )
            .in_("id", profile_ids)
            .execute()
        )

        return {
            item["id"]: item
            for item in (response.data or [])
        }

    except Exception as exc:
        raise HRLeaveServiceError(
            f"Unable to retrieve apprentice details: {exc}"
        ) from exc


def review_leave_application(
    supabase: Any,
    application_id: int,
    reviewer_user_id: str,
    decision: str,
    reviewer_comment: str = "",
) -> dict:
    """
    Approve or reject a pending leave application.

    Uses the transactional PostgreSQL RPC function.
    The authenticated Supabase session determines the reviewer identity.
    """

    if not application_id:
        raise HRLeaveServiceError("Application ID is required.")

    if not reviewer_user_id:
        raise HRLeaveServiceError("Reviewer user ID is required.")

    decision = decision.strip().lower()

    if decision not in VALID_REVIEW_STATUSES:
        raise HRLeaveServiceError(
            "Decision must be approved or rejected."
        )

    try:
        response = supabase.rpc(
            "hr_review_leave_application",
            {
                "p_application_id": application_id,
                "p_decision": decision,
                "p_comment": (
                    reviewer_comment.strip()
                    if reviewer_comment and reviewer_comment.strip()
                    else None
                ),
            },
        ).execute()

        if not response.data:
            raise HRLeaveServiceError(
                "The database did not return a review result."
            )

        return response.data

    except HRLeaveServiceError:
        raise

    except Exception as exc:
        raise HRLeaveServiceError(
            f"Unable to review leave application: {exc}"
        ) from exc
