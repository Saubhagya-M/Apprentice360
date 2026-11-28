from __future__ import annotations

import pandas as pd
import streamlit as st


def render_hr_user_management(supabase, user):
    """Read-only HR view of application accounts; account mutations are handled separately."""
    st.title("👥 User Management")
    st.caption("Review registered Apprentice360 accounts and their access status.")

    if not user or not user.get("id"):
        st.error("Unable to identify the signed-in user.")
        return

    # UI-level role check is not a substitute for database RLS.
    current_role = st.session_state.get("role")
    if current_role != "hr_admin":
        st.error("You are not authorized to access User Management.")
        return

    try:
        users_result = (
            supabase.table("users")
            .select("id, username, role, is_active, must_change_password, created_at, updated_at")
            .order("created_at", desc=True)
            .execute()
        )
        account_rows = users_result.data or []
    except Exception as error:
        st.error("Unable to load user accounts. Verify the HR SELECT policy on public.users.")
        st.caption(str(error))
        return

    try:
        profiles_result = (
            supabase.table("apprentice_profiles")
            .select("user_id, apprentice_code, full_name")
            .execute()
        )
        profile_rows = profiles_result.data or []
    except Exception as error:
        st.warning("Account data loaded, but apprentice identifiers could not be retrieved.")
        st.caption(str(error))
        profile_rows = []

    profile_by_user = {
        row.get("user_id"): row
        for row in profile_rows
        if row.get("user_id")
    }

    enriched_rows = []
    for account in account_rows:
        profile = profile_by_user.get(account.get("id"), {})
        enriched_rows.append({
            "username": account.get("username"),
            "apprentice_id": profile.get("apprentice_code", "—"),
            "full_name": profile.get("full_name", "—"),
            "role": account.get("role"),
            "account_status": "Active" if account.get("is_active") else "Inactive",
            "must_change_password": bool(account.get("must_change_password")),
            "created_at": account.get("created_at"),
            "user_id": account.get("id"),
        })

    total = len(enriched_rows)
    active = sum(1 for row in enriched_rows if row["account_status"] == "Active")
    inactive = total - active
    force_change = sum(1 for row in enriched_rows if row["must_change_password"])

    metric_cols = st.columns(4)
    metric_cols[0].metric("Total accounts", total)
    metric_cols[1].metric("Active accounts", active)
    metric_cols[2].metric("Inactive accounts", inactive)
    metric_cols[3].metric("Password change required", force_change)

    st.divider()
    search = st.text_input(
        "Search accounts",
        placeholder="Search username, Apprentice ID or name",
        key="hr_user_management_search",
    )
    role_filter = st.selectbox(
        "Filter by role",
        ["All roles", "apprentice", "hr_admin", "management"],
        key="hr_user_management_role",
    )
    status_filter = st.selectbox(
        "Filter by status",
        ["All statuses", "Active", "Inactive"],
        key="hr_user_management_status",
    )

    filtered_rows = enriched_rows
    if search.strip():
        needle = search.strip().casefold()
        filtered_rows = [
            row for row in filtered_rows
            if any(
                needle in str(row.get(field, "")).casefold()
                for field in ("username", "apprentice_id", "full_name")
            )
        ]
    if role_filter != "All roles":
        filtered_rows = [row for row in filtered_rows if row.get("role") == role_filter]
    if status_filter != "All statuses":
        filtered_rows = [
            row for row in filtered_rows
            if row.get("account_status") == status_filter
        ]

    st.subheader("Registered accounts")
    if filtered_rows:
        display_rows = [
            {
                "Username": row["username"],
                "Apprentice ID": row["apprentice_id"],
                "Full name": row["full_name"],
                "Role": row["role"],
                "Status": row["account_status"],
                "Must change password": "Yes" if row["must_change_password"] else "No",
                "Created at": row["created_at"],
            }
            for row in filtered_rows
        ]
        st.dataframe(
            pd.DataFrame(display_rows),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No accounts match the selected filters.")

    st.caption(
        "This first version is read-only. Account activation, role changes and password "
        "resets will be added only through HR-authorized server-side operations."
    )
