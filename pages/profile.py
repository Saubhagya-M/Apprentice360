
"""Apprentice profile page for Apprentice360."""

from datetime import date, datetime
import streamlit as st


PROFILE_FIELDS = (
    "apprentice_code, full_name, date_of_birth, gender, phone, "
    "alternate_phone, address, city, state, postal_code, "
    "college_name, university_name, qualification, specialization, "
    "department_id, supervisor_user_id, apprenticeship_start_date, "
    "apprenticeship_end_date, profile_status"
)


def _display(value):
    if value is None or value == "":
        return "Not provided"

    if isinstance(value, (date, datetime)):
        return value.strftime("%d %B %Y")

    return str(value)


def _show_field(label, value):
    st.caption(label)
    st.write(_display(value))


def render_profile(supabase, user):

    st.title("👤 My Profile")
    st.write(
        "Your registered personal, academic and apprenticeship details."
    )

    user_id = (user or {}).get("id")

    if not user_id:
        st.error("Your user session is missing. Please log in again.")
        return

    # Fetch apprentice profile
    try:
        result = (
            supabase.table("apprentice_profiles")
            .select(PROFILE_FIELDS)
            .eq("user_id", user_id)
            .maybe_single()
            .execute()
        )

        profile = result.data

    except Exception as e:
        st.error("Unable to load your profile.")

        with st.expander("Technical error details"):
            st.code(f"{type(e).__name__}: {e}")

        return

    # Check whether a profile exists
    if not profile:
        st.warning("No apprentice profile found for your account.")
        return

    # Fetch department name
    department_name = "Not assigned"
    department_id = profile.get("department_id")

    if department_id is not None:
        try:
            department_result = (
                supabase.table("departments")
                .select("department_name")
                .eq("id", department_id)
                .maybe_single()
                .execute()
            )

            department = department_result.data

            if department:
                department_name = (
                    department.get("name") or department_name
                )

        except Exception as e:
            department_name = "Unable to load"

            with st.expander("Department loading details"):
                st.code(f"{type(e).__name__}: {e}")

    # Apprenticeship Information
    st.subheader("Apprenticeship Information")

    col1, col2, col3 = st.columns(3)

    with col1:
        _show_field(
            "Apprentice ID",
            profile.get("apprentice_code")
        )

    with col2:
        _show_field("Department", department_name)

    with col3:
        _show_field(
            "Profile Status",
            profile.get("profile_status")
        )

    col1, col2 = st.columns(2)

    with col1:
        _show_field(
            "Start Date",
            profile.get("apprenticeship_start_date")
        )

    with col2:
        _show_field(
            "End Date",
            profile.get("apprenticeship_end_date")
        )

    # Personal Information
    st.divider()
    st.subheader("Personal Information")

    col1, col2, col3 = st.columns(3)

    with col1:
        _show_field("Full Name", profile.get("full_name"))

    with col2:
        _show_field("Date of Birth", profile.get("date_of_birth"))

    with col3:
        _show_field("Gender", profile.get("gender"))

    col1, col2 = st.columns(2)

    with col1:
        _show_field("Phone", profile.get("phone"))

    with col2:
        _show_field(
            "Alternate Phone",
            profile.get("alternate_phone")
        )

    _show_field("Address", profile.get("address"))

    col1, col2, col3 = st.columns(3)

    with col1:
        _show_field("City", profile.get("city"))

    with col2:
        _show_field("State", profile.get("state"))

    with col3:
        _show_field("Postal Code", profile.get("postal_code"))

    # Academic Information
    st.divider()
    st.subheader("Academic Information")

    col1, col2 = st.columns(2)

    with col1:
        _show_field(
            "College",
            profile.get("college_name")
        )

        _show_field(
            "Qualification",
            profile.get("qualification")
        )

    with col2:
        _show_field(
            "University",
            profile.get("university_name")
        )

        _show_field(
            "Specialization",
            profile.get("specialization")
        )

    st.info(
        "This page is read-only. Contact HR if your official "
        "information needs correction."
    )
