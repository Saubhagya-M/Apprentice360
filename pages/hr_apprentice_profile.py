import streamlit as st
from datetime import date, timedelta


def _safe_records(query, label):
    try:
        response = query.execute()
        return response.data or []
    except Exception as exc:
        st.error(f"Unable to load {label}.")
        st.caption(str(exc))
        return None


def render_hr_apprentice_profile(supabase, user):
    """Read-only consolidated apprentice profile view for HR."""

    st.title("HR Apprentice Profile Details")
    st.caption("View apprentice information, attendance, leave history and document status.")

    profiles = _safe_records(
        supabase.table("apprentice_profiles")
        .select(
            "id, user_id, apprentice_code, full_name, date_of_birth, gender, "
            "phone, alternate_phone, address, city, state, postal_code, "
            "college_name, university_name, qualification, specialization, "
            "department_id, supervisor_user_id, apprenticeship_start_date, "
            "apprenticeship_end_date, profile_status"
        )
        .order("full_name"),
        "apprentice directory",
    )
    if profiles is None:
        return
    if not profiles:
        st.info("No apprentice profiles are available.")
        return

    departments = _safe_records(
        supabase.table("departments").select("id, department_name, department_code"),
        "departments",
    )
    if departments is None:
        return
    department_map = {
        row["id"]: f'{row["department_name"]} ({row["department_code"]})'
        for row in departments
    }

    user_ids = [p["user_id"] for p in profiles if p.get("user_id")]
    accounts = []
    if user_ids:
        accounts = _safe_records(
            supabase.table("users")
            .select("id, username, is_active, role")
            .in_("id", user_ids),
            "apprentice account statuses",
        )
        if accounts is None:
            return
    account_map = {row["id"]: row for row in accounts}

    supervisor_ids = list({
        p["supervisor_user_id"] for p in profiles if p.get("supervisor_user_id")
    })
    supervisors = []
    if supervisor_ids:
        supervisors = _safe_records(
            supabase.table("users")
            .select("id, username")
            .in_("id", supervisor_ids),
            "supervisor names",
        )
        if supervisors is None:
            return
    supervisor_map = {row["id"]: row["username"] for row in supervisors}

    options = {
        f'{p["apprentice_code"]} — {p["full_name"]}': p["id"]
        for p in profiles
    }
    selected_label = st.selectbox(
        "Select Apprentice",
        list(options.keys()),
        key="hr_profile_apprentice_selector",
    )
    profile_id = options[selected_label]
    profile = next(p for p in profiles if p["id"] == profile_id)
    account = account_map.get(profile.get("user_id"), {})

    st.divider()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Apprentice ID", profile.get("apprentice_code") or "—")
    c2.metric("Profile Status", (profile.get("profile_status") or "—").title())
    c3.metric("Account", "Active" if account.get("is_active") else "Inactive")
    c4.metric("Department", department_map.get(profile.get("department_id"), "Unassigned"))

    overview_tab, attendance_tab, leave_tab, documents_tab = st.tabs(
        ["Overview", "Attendance", "Leave", "Documents"]
    )

    with overview_tab:
        st.subheader("Personal Information")
        left, right = st.columns(2)
        with left:
            st.write("**Full name:**", profile.get("full_name") or "—")
            st.write("**Date of birth:**", profile.get("date_of_birth") or "—")
            st.write("**Gender:**", profile.get("gender") or "—")
            st.write("**Phone:**", profile.get("phone") or "—")
            st.write("**Alternate phone:**", profile.get("alternate_phone") or "—")
        with right:
            st.write("**Address:**", profile.get("address") or "—")
            st.write("**City:**", profile.get("city") or "—")
            st.write("**State:**", profile.get("state") or "—")
            st.write("**Postal code:**", profile.get("postal_code") or "—")
            st.write("**Username:**", account.get("username") or "—")

        st.divider()
        st.subheader("Education")
        st.write("**College:**", profile.get("college_name") or "—")
        st.write("**University:**", profile.get("university_name") or "—")
        st.write("**Qualification:**", profile.get("qualification") or "—")
        st.write("**Specialization:**", profile.get("specialization") or "—")

        st.divider()
        st.subheader("Apprenticeship")
        st.write("**Department:**", department_map.get(profile.get("department_id"), "Unassigned"))
        st.write("**Supervisor:**", supervisor_map.get(profile.get("supervisor_user_id"), "Not assigned"))
        st.write("**Start date:**", profile.get("apprenticeship_start_date") or "—")
        st.write("**End date:**", profile.get("apprenticeship_end_date") or "—")
        st.caption("Official Apprentice ID and registered email are not editable here.")

    with attendance_tab:
        st.subheader("Attendance History")
        today = date.today()
        date_col1, date_col2 = st.columns(2)
        with date_col1:
            start_date = st.date_input(
                "From", value=today - timedelta(days=30),
                key=f"hr_attendance_from_{profile_id}",
            )
        with date_col2:
            end_date = st.date_input(
                "To", value=today, key=f"hr_attendance_to_{profile_id}",
            )

        if end_date < start_date:
            st.error("The end date cannot be earlier than the start date.")
        else:
            attendance = _safe_records(
                supabase.table("attendance")
                .select(
                    "attendance_date, check_in_at, check_out_at, status, "
                    "late_minutes, early_departure_minutes, working_minutes, "
                    "remarks, source"
                )
                .eq("apprentice_profile_id", profile_id)
                .gte("attendance_date", start_date.isoformat())
                .lte("attendance_date", end_date.isoformat())
                .order("attendance_date", desc=True),
                "attendance history",
            )
            if attendance is not None:
                present = sum(r.get("status") == "present" for r in attendance)
                absent = sum(r.get("status") == "absent" for r in attendance)
                half = sum(r.get("status") == "half_day" for r in attendance)
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Records", len(attendance))
                m2.metric("Present", present)
                m3.metric("Absent", absent)
                m4.metric("Half days", half)
                if attendance:
                    st.dataframe(attendance, use_container_width=True, hide_index=True)
                else:
                    st.info("No attendance records found for this period.")

    with leave_tab:
        st.subheader("Leave Balances")
        leave_year = st.number_input(
            "Leave year", min_value=2000, max_value=2100,
            value=date.today().year, step=1,
            key=f"hr_leave_year_{profile_id}",
        )
        balances = _safe_records(
            supabase.table("leave_balances")
            .select(
                "leave_type, leave_year, entitled_days, carry_forward_days, "
                "adjustment_days, used_days"
            )
            .eq("apprentice_profile_id", profile_id)
            .eq("leave_year", int(leave_year))
            .order("leave_type"),
            "leave balances",
        )
        if balances is not None:
            if balances:
                rows = []
                for row in balances:
                    entitled = float(row.get("entitled_days") or 0)
                    carry = float(row.get("carry_forward_days") or 0)
                    adjustment = float(row.get("adjustment_days") or 0)
                    used = float(row.get("used_days") or 0)
                    rows.append({
                        "Leave Type": row.get("leave_type"),
                        "Year": row.get("leave_year"),
                        "Entitled": entitled,
                        "Carry Forward": carry,
                        "Adjustment": adjustment,
                        "Used": used,
                        "Remaining": entitled + carry + adjustment - used,
                    })
                st.dataframe(rows, use_container_width=True, hide_index=True)
            else:
                st.info("No leave balance records found for this year.")

        st.divider()
        st.subheader("Leave Application History")
        leave_rows = _safe_records(
            supabase.table("leave_applications")
            .select(
                "id, leave_type, start_date, end_date, start_session, "
                "end_session, total_days, reason, status, submitted_at, "
                "reviewed_at, reviewer_comment"
            )
            .eq("apprentice_profile_id", profile_id)
            .order("submitted_at", desc=True),
            "leave application history",
        )
        if leave_rows is not None:
            if leave_rows:
                st.dataframe(leave_rows, use_container_width=True, hide_index=True)
            else:
                st.info("No leave applications found.")

    with documents_tab:
        st.subheader("Uploaded Documents")
        documents = _safe_records(
            supabase.table("documents")
            .select(
                "id, document_type, original_filename, file_size, mime_type, "
                "status, verification_status, verification_comment, "
                "uploaded_at, verified_at"
            )
            .eq("owner_user_id", profile.get("user_id"))
            .order("uploaded_at", desc=True),
            "uploaded documents",
        )
        if documents is not None:
            if documents:
                st.dataframe(documents, use_container_width=True, hide_index=True)
                st.caption(
                    "Document metadata and verification status only. "
                    "Private Storage paths and download links are not exposed."
                )
            else:
                st.info("No documents found for this apprentice.")
