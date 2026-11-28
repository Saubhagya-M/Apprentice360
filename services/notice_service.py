
"""Apprentice360 - Notice Management Service."""

from datetime import datetime, timezone
from typing import Any


class NoticeServiceError(Exception):
    """Raised when a notice operation fails."""


VALID_AUDIENCES = {
    "all",
    "apprentice",
    "hr_admin",
    "management",
}

VALID_PRIORITIES = {
    "low",
    "normal",
    "high",
    "urgent",
}

VALID_STATUSES = {
    "draft",
    "published",
    "archived",
}


def get_notices(
    supabase: Any,
    include_all: bool = False,
) -> list[dict]:
    """Retrieve notices. RLS determines which records are visible."""

    try:
        query = (
            supabase.table("notices")
            .select("*")
            .order("publish_at", desc=True)
        )

        if not include_all:
            query = query.eq("status", "published")

        response = query.execute()
        return response.data or []

    except Exception as exc:
        raise NoticeServiceError(
            f"Unable to retrieve notices: {exc}"
        ) from exc


def create_notice(
    supabase: Any,
    user_id: str,
    title: str,
    content: str,
    category: str,
    priority: str,
    audience: str,
    publish_at: str,
    expires_at: str | None = None,
    department_id: int | None = None,
    status: str = "draft",
) -> dict:
    """Create a notice. HR authorization is enforced by RLS."""

    if not user_id:
        raise NoticeServiceError("User ID is required.")

    if not title or not title.strip():
        raise NoticeServiceError("Notice title is required.")

    if not content or not content.strip():
        raise NoticeServiceError("Notice content is required.")

    audience = audience.strip().lower()
    priority = priority.strip().lower()
    status = status.strip().lower()

    if audience not in VALID_AUDIENCES:
        raise NoticeServiceError("Invalid notice audience.")

    if priority not in VALID_PRIORITIES:
        raise NoticeServiceError("Invalid notice priority.")

    if status not in VALID_STATUSES:
        raise NoticeServiceError("Invalid notice status.")

    if not category or not category.strip():
        raise NoticeServiceError("Notice category is required.")

    if expires_at and expires_at <= publish_at:
        raise NoticeServiceError(
            "Expiry must be later than publication time."
        )

    payload = {
        "title": title.strip(),
        "content": content.strip(),
        "category": category.strip(),
        "priority": priority,
        "audience": audience,
        "department_id": department_id,
        "publish_at": publish_at,
        "expires_at": expires_at,
        "status": status,
        "created_by_user_id": user_id,
        "updated_by_user_id": user_id,
    }

    try:
        response = (
            supabase.table("notices")
            .insert(payload)
            .execute()
        )

        if not response.data:
            raise NoticeServiceError("Notice was not created.")

        return response.data[0]

    except NoticeServiceError:
        raise
    except Exception as exc:
        raise NoticeServiceError(
            f"Unable to create notice: {exc}"
        ) from exc


def update_notice(
    supabase: Any,
    user_id: str,
    notice_id: int,
    updates: dict,
) -> dict:
    """Update a notice. HR authorization is enforced by RLS."""

    if not user_id or not notice_id:
        raise NoticeServiceError(
            "User ID and notice ID are required."
        )

    allowed_fields = {
        "title",
        "content",
        "category",
        "priority",
        "audience",
        "department_id",
        "publish_at",
        "expires_at",
        "status",
    }

    if not updates or not set(updates).issubset(allowed_fields):
        raise NoticeServiceError("Invalid notice update fields.")

    if "priority" in updates:
        if updates["priority"] not in VALID_PRIORITIES:
            raise NoticeServiceError("Invalid notice priority.")

    if "audience" in updates:
        if updates["audience"] not in VALID_AUDIENCES:
            raise NoticeServiceError("Invalid notice audience.")

    if "status" in updates:
        if updates["status"] not in VALID_STATUSES:
            raise NoticeServiceError("Invalid notice status.")

    if "title" in updates and not str(updates["title"]).strip():
        raise NoticeServiceError("Notice title cannot be empty.")

    if "content" in updates and not str(updates["content"]).strip():
        raise NoticeServiceError("Notice content cannot be empty.")

    if "category" in updates and not str(updates["category"]).strip():
        raise NoticeServiceError("Notice category cannot be empty.")

    if "publish_at" in updates and "expires_at" in updates:
        if (
            updates["expires_at"]
            and updates["expires_at"] <= updates["publish_at"]
        ):
            raise NoticeServiceError(
                "Expiry must be later than publication time."
            )

    payload = dict(updates)
    payload["updated_by_user_id"] = user_id
    payload["updated_at"] = datetime.now(timezone.utc).isoformat()

    try:
        response = (
            supabase.table("notices")
            .update(payload)
            .eq("id", notice_id)
            .execute()
        )

        if not response.data:
            raise NoticeServiceError(
                "Notice could not be updated."
            )

        return response.data[0]

    except NoticeServiceError:
        raise
    except Exception as exc:
        raise NoticeServiceError(
            f"Unable to update notice: {exc}"
        ) from exc


def archive_notice(
    supabase: Any,
    user_id: str,
    notice_id: int,
) -> dict:
    """Archive a notice instead of permanently deleting it."""

    return update_notice(
        supabase,
        user_id,
        notice_id,
        {"status": "archived"},
    )
