
"""My Attendance page for Apprentice360."""

import calendar
from datetime import date

import pandas as pd
import streamlit as st

from services.attendance_service import (
    get_apprentice_attendance,
    get_attendance_summary,
)


STATUS_LABELS = {
    "present": "Present",
    "absent": "Absent",
    "half_day": "Half Day",
    "leave": "Leave",
    "holiday": "Holiday",
    "weekend": "Weekend",
}


def format_time(value):
    """Format a timestamp for display."""
    if not value:
        return "—"

    try:
        return pd.to_datetime(value, utc=True).tz_convert(
            "Asia/Kolkata"
        ).strftime("%I:%M %p")
    except (ValueError, TypeError):
        return str(value)

def render_attendance_calendar(records, selected_year, selected_month):

    st.subheader("Monthly Attendance Calendar")

    import calendar

    cal = calendar.Calendar(firstweekday=6)  # Sunday first

    status_symbols = {
        "present": "🟢",
        "absent": "🔴",
        "half_day": "🟡",
        "leave": "🔵",
        "holiday": "🟣",
        "weekend": "⚪",
    }

    attendance_by_date = {
        str(record["attendance_date"]): record["status"]
        for record in records
    }

    weekdays = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]

    header = st.columns(7)

    for col, day in zip(header, weekdays):
        col.markdown(f"**{day}**")

    weeks = cal.monthdayscalendar(selected_year, selected_month)

    for week in weeks:
        columns = st.columns(7)

        for col, day in zip(columns, week):

            if day == 0:
                col.write(" ")
                continue

            current_date = date(
                selected_year,
                selected_month,
                day
            )

            date_key = current_date.isoformat()
            status = attendance_by_date.get(date_key)

            if status:
                symbol = status_symbols.get(status, "⚫")
                col.markdown(
                    f"**{day}** {symbol}",
                    help=f"{date_key}: {status.replace('_', ' ').title()}"
                )
            else:
                col.write(f"{day}")

    st.caption(
        "🟢 Present  🔴 Absent  🟡 Half Day  "
        "🔵 Leave  🟣 Holiday  ⚪ Weekend"
    )


def render_attendance(supabase, user):

    st.title("📅 My Attendance")
    st.write("View your monthly attendance records and working hours.")

    user_id = (user or {}).get("id")

    if not user_id:
        st.error("Your session has expired. Please log in again.")
        return

    # Date filters
    today = date.today()

    col1, col2 = st.columns(2)

    with col1:
        selected_month = st.selectbox(
            "Select Month",
            options=list(range(1, 13)),
            index=today.month - 1,
            format_func=lambda m: calendar.month_name[m],
        )

    with col2:
        selected_year = st.selectbox(
            "Select Year",
            options=list(range(today.year - 3, today.year + 1)),
            index=3,
        )

    start_date = date(selected_year, selected_month, 1)

    last_day = calendar.monthrange(
        selected_year, selected_month
    )[1]

    end_date = date(selected_year, selected_month, last_day)

    # Fetch attendance
    try:
        with st.spinner("Loading attendance records..."):
            records = get_apprentice_attendance(
                supabase,
                user_id,
                start_date,
                end_date,
            )

    except Exception as e:
        st.error("Unable to load attendance records.")

        with st.expander("Technical error details"):
            st.code(f"{type(e).__name__}: {e}")

        return

    summary = get_attendance_summary(records)

    # Summary cards
    st.subheader(
        f"Attendance Summary — {calendar.month_name[selected_month]} {selected_year}"
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Present", summary["present"])
    col2.metric("Absent", summary["absent"])
    col3.metric("Half Day", summary["half_day"])
    col4.metric(
        "Attendance %",
        f'{summary["attendance_percentage"]:.2f}%'
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("Leave", summary["leave"])
    col2.metric("Holidays", summary["holiday"])
    col3.metric("Weekends", summary["weekend"])

    st.divider()
    st.divider()

    render_attendance_calendar(
        records,
        selected_year,
        selected_month
    )

    st.divider()
    # Additional statistics
    total_minutes = summary["working_minutes"]
    hours, minutes = divmod(total_minutes, 60)

    col1, col2 = st.columns(2)

    col1.metric(
        "Total Working Hours",
        f"{hours}h {minutes}m",
    )

    col2.metric(
        "Total Late Minutes",
        summary["late_minutes"],
    )

    st.divider()
    st.subheader("Attendance History")

    if not records:
        st.info("No attendance records found for this month.")
        return

    # Prepare table data
    table_data = []

    for record in records:
        table_data.append({
            "Date": record.get("attendance_date"),
            "Check In": format_time(record.get("check_in_at")),
            "Check Out": format_time(record.get("check_out_at")),
            "Status": STATUS_LABELS.get(
                record.get("status"),
                record.get("status", "Unknown"),
            ),
            "Late (min)": record.get("late_minutes", 0),
            "Early Departure (min)": record.get(
                "early_departure_minutes", 0
            ),
            "Working Hours": round(
                (record.get("working_minutes", 0) or 0) / 60,
                2,
            ),
            "Remarks": record.get("remarks") or "—",
        })

    df = pd.DataFrame(table_data)

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
    )

    # Download report
    csv_data = df.to_csv(index=False).encode("utf-8-sig")

    st.download_button(
        label="⬇️ Download Attendance Report (CSV)",
        data=csv_data,
        file_name=(
            f"attendance_{selected_year}_{selected_month:02d}.csv"
        ),
        mime="text/csv",
    )

    st.caption(
        "Attendance records are read-only. Contact HR for corrections."
    )
