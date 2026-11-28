
from datetime import datetime, timezone


def get_notifications(supabase, user_id, limit=50):
    """Fetch notifications belonging to the logged-in user."""
    try:
        response = (
            supabase.table("notifications")
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return response.data or []

    except Exception as e:
        raise Exception(f"Unable to load notifications: {e}")


def get_unread_count(supabase, user_id):
    """Return the number of unread notifications."""
    try:
        response = (
            supabase.table("notifications")
            .select("id", count="exact")
            .eq("user_id", user_id)
            .eq("is_read", False)
            .execute()
        )
        return response.count or 0

    except Exception as e:
        raise Exception(f"Unable to count unread notifications: {e}")


def mark_notification_read(supabase, notification_id):
    """Mark one notification as read through the secure RPC."""
    try:
        response = supabase.rpc(
            "mark_notification_read",
            {"p_notification_id": notification_id}
        ).execute()

        return response.data is True

    except Exception as e:
        raise Exception(f"Unable to mark notification as read: {e}")

def mark_all_notifications_read(supabase):
    """Mark all notifications belonging to the logged-in user as read."""
    try:
        response = supabase.rpc(
            "mark_all_notifications_read",
            {}
        ).execute()

        return response.data or 0

    except Exception as e:
        raise Exception(f"Unable to mark all notifications as read: {e}")
