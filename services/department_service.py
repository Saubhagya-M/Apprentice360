
from datetime import datetime, timezone


def get_departments(supabase, include_inactive=True):
    """Fetch departments, optionally excluding inactive departments."""
    query = (
        supabase.table("departments")
        .select("*")
        .order("department_name")
    )

    if not include_inactive:
        query = query.eq("is_active", True)

    response = query.execute()
    return response.data or []


def get_active_departments(supabase):
    """Fetch only active departments."""
    return get_departments(supabase, include_inactive=False)


def create_department(
    supabase,
    department_code,
    department_name,
    description=None,
    location=None,
    head_user_id=None
):
    """Create a new department."""

    data = {
        "department_code": department_code.strip().upper(),
        "department_name": department_name.strip(),
        "description": description.strip() if description else None,
        "location": location.strip() if location else None,
        "head_user_id": head_user_id or None,
        "is_active": True
    }

    response = (
        supabase.table("departments")
        .insert(data)
        .execute()
    )

    return response.data[0] if response.data else None


def update_department(
    supabase,
    department_id,
    department_code,
    department_name,
    description=None,
    location=None,
    head_user_id=None
):
    """Update department information."""

    data = {
        "department_code": department_code.strip().upper(),
        "department_name": department_name.strip(),
        "description": description.strip() if description else None,
        "location": location.strip() if location else None,
        "head_user_id": head_user_id or None,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }

    response = (
        supabase.table("departments")
        .update(data)
        .eq("id", department_id)
        .execute()
    )

    return response.data[0] if response.data else None


def set_department_status(supabase, department_id, is_active):
    """Activate or deactivate a department."""

    response = (
        supabase.table("departments")
        .update({
            "is_active": is_active,
            "updated_at": datetime.now(timezone.utc).isoformat()
        })
        .eq("id", department_id)
        .execute()
    )

    return response.data[0] if response.data else None
