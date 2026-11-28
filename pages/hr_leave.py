
import streamlit as st
import pandas as pd

from services.hr_leave_service import (
    HRLeaveServiceError,
    get_all_leave_applications,
    get_apprentice_details,
    review_leave_application,
)


def render_hr_leave(supabase, user):

    st.title("HR Leave Management")
    st.caption("Review and manage apprentice leave applications.")

    # Verify HR user
    user_id = user.get("id") if isinstance(user, dict) else None

    if not user_id:
        st.error("Unable to identify the logged-in HR user.")
        return

    # --------------------------------------------------
    # APPLICATION FILTER
    # --------------------------------------------------

    st.subheader("Leave Applications")

    selected_status = st.selectbox(
        "Filter by Status",
        options=[
            "all",
            "pending",
            "approved",
            "rejected",
            "cancelled",
        ],
        format_func=lambda x: x.replace("_", " ").title(),
    )

    try:
        applications = get_all_leave_applications(
            supabase,
            selected_status,
        )

    except HRLeaveServiceError as exc:
        st.error(str(exc))
        return

    # --------------------------------------------------
    # SUMMARY METRICS
    # --------------------------------------------------

    try:
        all_applications = get_all_leave_applications(
            supabase,
            "all",
        )

        pending_count = sum(
            1 for item in all_applications
            if item.get("status") == "pending"
        )

        approved_count = sum(
            1 for item in all_applications
            if item.get("status") == "approved"
        )

        rejected_count = sum(
            1 for item in all_applications
            if item.get("status") == "rejected"
        )

        col1, col2, col3 = st.columns(3)

        col1.metric("Pending", pending_count)
        col2.metric("Approved", approved_count)
        col3.metric("Rejected", rejected_count)

    except HRLeaveServiceError as exc:
        st.warning(f"Unable to load summary: {exc}")

    st.divider()

    if not applications:
        st.info("No leave applications found for this filter.")
        return

    # --------------------------------------------------
    # APPRENTICE DETAILS
    # --------------------------------------------------

    profile_ids = list({
        item["apprentice_profile_id"]
        for item in applications
        if item.get("apprentice_profile_id") is not None
    })

    try:
        apprentice_details = get_apprentice_details(
            supabase,
            profile_ids,
        )

    except HRLeaveServiceError as exc:
        st.error(str(exc))
        return

    # --------------------------------------------------
    # APPLICATION TABLE
    # --------------------------------------------------

    display_records = []

    for application in applications:

        apprentice = apprentice_details.get(
            application.get("apprentice_profile_id"),
            {},
        )

        display_records.append({
            "Application ID": application.get("id"),
            "Apprentice ID": apprentice.get("apprentice_code", "N/A"),
            "Apprentice Name": apprentice.get("full_name", "N/A"),
            "Leave Type": str(
                application.get("leave_type", "")
            ).title(),
            "Start Date": application.get("start_date"),
            "End Date": application.get("end_date"),
            "Days": application.get("total_days"),
            "Status": str(
                application.get("status", "")
            ).title(),
        })

    st.dataframe(
        pd.DataFrame(display_records),
        use_container_width=True,
        hide_index=True,
    )

    # --------------------------------------------------
    # REVIEW APPLICATION
    # --------------------------------------------------

    st.divider()
    st.subheader("Review Leave Application")

    reviewable_applications = [
        item for item in applications
        if item.get("status") == "pending"
    ]

    if not reviewable_applications:
        st.info("There are no pending applications to review.")
        return

    application_options = {
        (
            f"Application #{item['id']} - "
            f"{apprentice_details.get(item.get('apprentice_profile_id'), {}).get('full_name', 'Unknown Apprentice')}"
        ): item
        for item in reviewable_applications
    }

    selected_label = st.selectbox(
        "Select Pending Application",
        options=list(application_options.keys()),
    )

    selected_application = application_options[selected_label]

    apprentice = apprentice_details.get(
        selected_application.get("apprentice_profile_id"),
        {},
    )

    with st.container(border=True):

        st.markdown("### Application Details")

        col1, col2 = st.columns(2)

        with col1:
            st.write(
                "**Apprentice Name:**",
                apprentice.get("full_name", "N/A"),
            )
            st.write(
                "**Apprentice ID:**",
                apprentice.get("apprentice_code", "N/A"),
            )
            st.write(
                "**Leave Type:**",
                str(selected_application.get("leave_type", "")).title(),
            )

        with col2:
            st.write(
                "**Start Date:**",
                selected_application.get("start_date"),
            )
            st.write(
                "**End Date:**",
                selected_application.get("end_date"),
            )
            st.write(
                "**Total Days:**",
                selected_application.get("total_days"),
            )

        st.write(
            "**Starting Session:**",
            selected_application.get("start_session"),
        )
        st.write(
            "**Ending Session:**",
            selected_application.get("end_session"),
        )

        st.write("**Reason:**")
        st.info(selected_application.get("reason", "Not provided"))

        st.write(
            "**Contact Number:**",
            selected_application.get("contact_number") or "Not provided",
        )

        reviewer_comment = st.text_area(
            "HR Review Comment",
            placeholder="Enter your remarks...",
            max_chars=1000,
            key=f"review_comment_{selected_application['id']}",
        )

        col1, col2 = st.columns(2)

        with col1:
            approve = st.button(
                "Approve Application",
                type="primary",
                use_container_width=True,
            )

        with col2:
            reject = st.button(
                "Reject Application",
                type="secondary",
                use_container_width=True,
            )

        
        if approve or reject:

            decision = "approved" if approve else "rejected"

            try:
                with st.spinner("Updating application..."):

                    result = review_leave_application(
                        supabase=supabase,
                        application_id=selected_application["id"],
                        reviewer_user_id=user_id,
                        decision=decision,
                        reviewer_comment=reviewer_comment,
                    )

                if result.get("success"):
                    st.success(
                        f"Application #{result['application_id']} "
                        f"has been {result['decision']} successfully."
                    )
                else:
                    st.error("The database did not confirm the review.")

                st.rerun()

            except HRLeaveServiceError as exc:
                st.error(str(exc))
            except Exception as exc:
                st.error(f"Unexpected review error: {exc}")

