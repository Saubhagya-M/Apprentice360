
"""HR Attendance Management page for Apprentice360."""

from datetime import date, time, datetime

import streamlit as st

from services.hr_attendance_service import (
    get_all_apprentices,
    get_attendance_for_date,
    save_attendance,
)


STATUS_OPTIONS = [
    "present",
    "absent",
    "half_day",
    "leave",
    "holiday",
    "weekend",
]

STATUS_LABELS = {
    "present": "Present",
    "absent": "Absent",
    "half_day": "Half Day",
    "leave": "Leave",
    "holiday": "Holiday",
    "weekend": "Weekend",
}


def parse_time(value):
    """Convert a database timestamp into a Python time."""
    if not value:
        return None

    try:
        return datetime.fromisoformat(
            value.replace("Z", "+00:00")
        ).astimezone().time().replace(tzinfo=None)
    except (ValueError, AttributeError):
        return None


def render_hr_attendance(supabase, user):

    st.title("🗓️ HR Attendance Management")
    st.write("Mark and update apprentice attendance records.")

    user_id = (user or {}).get("id")

    if not user_id:
        st.error("User session is missing. Please log in again.")
        return

    # Fetch apprentices
    try:
        apprentices = get_all_apprentices(supabase)

    except Exception as e:
        st.error("Unable to load apprentice records.")
        with st.expander("Technical error details"):
            st.code(f"{type(e).__name__}: {e}")
        return

    if not apprentices:
        st.warning("No apprentice profiles were found.")
        return

    apprentice_options = {
        (
            f'{a["apprentice_code"]} - {a["full_name"]}'
        ): a
        for a in apprentices
    }

    st.subheader("Select Apprentice")

    selected_label = st.selectbox(
        "Apprentice",
        options=list(apprentice_options.keys()),
    )

    selected_apprentice = apprentice_options[selected_label]
    profile_id = selected_apprentice["id"]

    st.divider()

    attendance_date = st.date_input(
        "Attendance Date",
        value=date.today(),
        max_value=date.today(),
    )

    # Load existing attendance for the selected date
    try:
        records = get_attendance_for_date(
            supabase,
            attendance_date,
        )

    except Exception as e:
        st.error("Unable to load existing attendance.")
        with st.expander("Technical error details"):
            st.code(f"{type(e).__name__}: {e}")
        return

    existing_record = next(
        (
            record for record in records
            if record["apprentice_profile_id"] == profile_id
        ),
        None,
    )

    if existing_record:
        st.info(
            "An attendance record already exists for this apprentice "
            "and date. Saving will update that record."
        )
    else:
        st.caption("No attendance record exists for this date yet.")

    # Default form values
    default_status = (
        existing_record.get("status")
        if existing_record
        else "present"
    )

    default_check_in = (
        parse_time(existing_record.get("check_in_at"))
        if existing_record else None
    )

    default_check_out = (
        parse_time(existing_record.get("check_out_at"))
        if existing_record else None
    )

    default_late = (
        existing_record.get("late_minutes", 0)
        if existing_record else 0
    )

    default_early = (
        existing_record.get("early_departure_minutes", 0)
        if existing_record else 0
    )

    default_remarks = (
        existing_record.get("remarks") or ""
        if existing_record else ""
    )

    st.subheader("Attendance Details")

    with st.form("hr_attendance_form"):

        status = st.selectbox(
            "Attendance Status",
            options=STATUS_OPTIONS,
            index=STATUS_OPTIONS.index(default_status),
            format_func=lambda x: STATUS_LABELS[x],
        )

        col1, col2 = st.columns(2)

        with col1:
            check_in = st.time_input(
                "Check-in Time",
                value=default_check_in or time(9, 0),
            )

        with col2:
            check_out = st.time_input(
                "Check-out Time",
                value=default_check_out or time(17, 0),
            )

        col1, col2 = st.columns(2)

        with col1:
            late_minutes = st.number_input(
                "Late Minutes",
                min_value=0,
                max_value=1440,
                value=int(default_late),
                step=5,
            )

        with col2:
            early_departure_minutes = st.number_input(
                "Early Departure Minutes",
                min_value=0,
                max_value=1440,
                value=int(default_early),
                step=5,
            )

        remarks = st.text_area(
            "Remarks",
            value=default_remarks,
            placeholder="Enter remarks if required...",
        )

        submitted = st.form_submit_button(
            "Save Attendance",
            type="primary",
            use_container_width=True,
        )

    if submitted:

        # Non-working statuses do not require time entries.
        if status in ("absent", "leave", "holiday", "weekend"):
            selected_check_in = None
            selected_check_out = None
        else:
            selected_check_in = check_in
            selected_check_out = check_out

        try:
            with st.spinner("Saving attendance..."):
                save_attendance(
                    supabase=supabase,
                    apprentice_profile_id=profile_id,
                    attendance_date=attendance_date,
                    status=status,
                    check_in=selected_check_in,
                    check_out=selected_check_out,
                    late_minutes=int(late_minutes),
                    early_departure_minutes=int(
                        early_departure_minutes
                    ),
                    remarks=remarks,
                    marked_by_user_id=user_id,
                )

            st.success("Attendance saved successfully.")
            st.rerun()

        except Exception as e:
            st.error("Unable to save attendance.")
            with st.expander("Technical error details"):
                st.code(f"{type(e).__name__}: {e}")
