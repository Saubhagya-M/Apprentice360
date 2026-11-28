
import streamlit as st
import pandas as pd
from datetime import date

from services.leave_service import (
    LeaveServiceError,
    calculate_leave_days,
    submit_leave_application,
    get_leave_history,
    get_leave_balances,
)


def get_user_id(user):
    """Support both dictionary and Supabase user objects."""
    if isinstance(user, dict):
        return user.get("id")

    return getattr(user, "id", None)


def render_leave(supabase, user):

    st.title("Leave Management")
    st.caption("Apply for leave and track your applications.")

    user_id = get_user_id(user)

    if not user_id:
        st.error("Unable to identify your logged-in account.")
        return

    # --------------------------------------------------
    # LEAVE APPLICATION FORM
    # --------------------------------------------------

   
    st.subheader("Apply for Leave")

    with st.container(border=True):

        leave_type = st.selectbox(
            "Leave Type",
            options=["casual", "medical"],
            format_func=lambda x: {
                "casual": "Casual Leave",
                "medical": "Medical Leave",
            }[x],
        )

        col1, col2 = st.columns(2)

        with col1:
            start_date = st.date_input(
                "Start Date",
                value=date.today(),
                min_value=date.today(),
                key="leave_start_date",
            )

        with col2:
            end_date = st.date_input(
                "End Date",
                value=date.today(),
                min_value=date.today(),
                key="leave_end_date",
            )

        col3, col4 = st.columns(2)

        with col3:
            start_session = st.selectbox(
                "Starting Session",
                ["full_day", "first_half", "second_half"],
                format_func=lambda x: {
                    "full_day": "Full Day",
                    "first_half": "First Half",
                    "second_half": "Second Half",
                }[x],
            )

        with col4:
            end_session = st.selectbox(
                "Ending Session",
                ["full_day", "first_half", "second_half"],
                format_func=lambda x: {
                    "full_day": "Full Day",
                    "first_half": "First Half",
                    "second_half": "Second Half",
                }[x],
            )

        try:
            total_days = calculate_leave_days(
                start_date,
                end_date,
                start_session,
                end_session,
            )

            st.info(
                f"Calculated leave duration: {total_days} day(s)"
            )

        except LeaveServiceError as exc:
            total_days = None
            st.warning(str(exc))

        reason = st.text_area(
            "Reason for Leave",
            placeholder="Explain why you need leave...",
            max_chars=1000,
        )

        contact_number = st.text_input(
            "Contact Number During Leave",
            placeholder="Enter your contact number",
        )

        if st.button(
            "Submit Leave Application",
            type="primary",
            use_container_width=True,
        ):

            if not reason.strip():
                st.error("Please enter your reason for leave.")

            elif total_days is None:
                st.error("Please correct the leave dates or sessions.")

            else:
                try:
                    with st.spinner("Submitting your application..."):

                        result = submit_leave_application(
                            supabase=supabase,
                            user_id=user_id,
                            leave_type=leave_type,
                            start_date=start_date,
                            end_date=end_date,
                            start_session=start_session,
                            end_session=end_session,
                            reason=reason,
                            contact_number=contact_number,
                        )

                    st.success(
                        f"Leave application submitted successfully! "
                        f"Application ID: {result['id']}"
                    )

                    st.rerun()

                except LeaveServiceError as exc:
                    st.error(str(exc))
