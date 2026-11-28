
"""Apprentice360 - Apprentice Dashboard UI."""

import streamlit as st
import pandas as pd

from datetime import date
from services.dashboard_service import (
    get_dashboard_data,
    DashboardServiceError,
)


def render_dashboard(supabase, user):

    st.title("🎓 Apprentice Dashboard")
    st.caption("Your apprenticeship overview")

    try:
        with st.spinner("Loading your dashboard..."):
            data = get_dashboard_data(supabase, user)

    except DashboardServiceError as exc:
        st.error(str(exc))
        return

    profile = data["profile"]

    # -------------------------------------------------
    # Welcome section
    # -------------------------------------------------

    st.subheader(f"Welcome, {profile.get('full_name', 'Apprentice')}")

    st.write(
        f"Apprentice ID: **{profile.get('apprentice_code', 'N/A')}**"
    )

    st.write(
        f"Apprenticeship period: "
        f"**{profile.get('apprenticeship_start_date', 'N/A')}** "
        f"to **{profile.get('apprenticeship_end_date', 'N/A')}**"
    )

    st.divider()

    # -------------------------------------------------
    # Attendance summary
    # -------------------------------------------------

    st.subheader("📅 Attendance Overview")

    attendance_col1, attendance_col2, attendance_col3, attendance_col4 = (
        st.columns(4)
    )

    attendance_col1.metric(
        "Present Days",
        data["present_days"],
    )

    attendance_col2.metric(
        "Half Days",
        data["half_days"],
    )

    attendance_col3.metric(
        "Absent Days",
        data["absent_days"],
    )

    attendance_col4.metric(
        "Attendance %",
        f"{data['attendance_percentage']:.1f}%",
    )

    today_record = data["today_attendance"]

    if today_record:
        st.success(
            f"Today's attendance: "
            f"{today_record.get('status', 'Recorded').replace('_', ' ').title()}"
        )
    else:
        st.info("Today's attendance has not been recorded yet.")

    st.divider()

    # -------------------------------------------------
    # Leave balances
    # -------------------------------------------------

    st.subheader("🏖️ Leave Balance")

    balances = {
        item["leave_type"]: item
        for item in data["balances"]
    }

    casual = balances.get("casual", {})
    medical = balances.get("medical", {})

    def remaining_days(balance):
        if not balance:
            return 0

        return (
            float(balance.get("entitled_days", 0))
            + float(balance.get("carry_forward_days", 0))
            + float(balance.get("adjustment_days", 0))
            - float(balance.get("used_days", 0))
        )

    leave_col1, leave_col2 = st.columns(2)

    casual_remaining = remaining_days(casual)
    medical_remaining = remaining_days(medical)

    with leave_col1:
        st.metric(
            "Casual Leave Remaining",
            f"{casual_remaining:g} days",
        )

    with leave_col2:
        st.metric(
            "Medical Leave Remaining",
            f"{medical_remaining:g} days",
        )

    st.caption(
        f"Leave year: {data['leave_year']} "
        f"(apprenticeship anniversary cycle)"
    )

    if not data["balances"]:
        st.warning(
            "Your leave balances have not been initialized. "
            "Please contact HR."
        )

    st.divider()

    # -------------------------------------------------
    # Recent leave applications
    # -------------------------------------------------

    st.subheader("📋 Recent Leave Applications")

    leaves = data["leaves"]

    if leaves:
        leave_rows = []

        for item in leaves:
            leave_rows.append({
                "Application ID": item["id"],
                "Leave Type": item["leave_type"].title(),
                "Start Date": item["start_date"],
                "End Date": item["end_date"],
                "Days": item["total_days"],
                "Status": item["status"].title(),
            })

        st.dataframe(
            pd.DataFrame(leave_rows),
            use_container_width=True,
            hide_index=True,
        )

    else:
        st.info("You have not submitted any leave applications.")

    st.divider()

    # -------------------------------------------------
    # Recent attendance
    # -------------------------------------------------

    st.subheader("🕒 Recent Attendance")

    attendance = data["attendance"][:10]

    if attendance:
        attendance_rows = []

        for item in attendance:
            attendance_rows.append({
                "Date": item["attendance_date"],
                "Check In": item.get("check_in_at") or "—",
                "Check Out": item.get("check_out_at") or "—",
                "Status": item.get("status", "N/A").title(),
            })

        st.dataframe(
            pd.DataFrame(attendance_rows),
            use_container_width=True,
            hide_index=True,
        )

    else:
        st.info("No attendance records found for this month.")

    st.divider()

    st.caption(
        "Apprentice360 | Your apprenticeship, managed digitally."
    )
