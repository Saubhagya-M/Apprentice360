
import os
import requests
import streamlit as st
from datetime import date
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "")

REGISTER_FUNCTION = f"{SUPABASE_URL}/functions/v1/register-apprentice"


def render_hr_apprentices(supabase, user):
    st.title("Apprentice Management")
    st.caption("Register and manage apprenticeship accounts.")

    st.subheader("Register New Apprentice")

    # Load active departments
    try:
        department_result = (
            supabase.table("departments")
            .select("id, department_code, department_name")
            .eq("is_active", True)
            .order("department_name")
            .execute()
        )
        departments = department_result.data or []
    except Exception:
        st.error("Unable to load departments.")
        return

    if not departments:
        st.warning("No active departments found. Create a department first.")
        return

    department_options = {
        f"{d['department_name']} ({d['department_code']})": d["id"]
        for d in departments
    }

    # Load possible supervisors
    try:
        supervisor_result = (
            supabase.table("users")
            .select("id, username, role")
            .in_("role", ["hr_admin", "management"])
            .eq("is_active", True)
            .execute()
        )
        supervisors = supervisor_result.data or []
    except Exception:
        supervisors = []

    supervisor_options = {
        f"{s['username']} ({s['role']})": s["id"]
        for s in supervisors
    }

    with st.form("register_apprentice_form"):
        st.markdown("### Account Information")

        apprentice_id = st.text_input(
            "Apprentice ID *",
            placeholder="Enter official Apprentice ID"
        )

        email = st.text_input(
            "Registered Email Address *"
        )

        st.markdown("### Personal Information")

        full_name = st.text_input("Full Name *")

        col1, col2 = st.columns(2)

        with col1:
            dob = st.date_input(
                "Date of Birth",
                value=None,
                min_value=date(1950, 1, 1),
                max_value=date.today()
            )

            gender = st.selectbox(
                "Gender",
                ["Not specified", "Male", "Female", "Other"]
            )

            phone = st.text_input("Phone Number")

        with col2:
            alternate_phone = st.text_input("Alternate Phone Number")
            city = st.text_input("City")
            state = st.text_input("State")

        address = st.text_area("Address")
        postal_code = st.text_input("Postal Code")

        st.markdown("### Educational Information")

        college_name = st.text_input("College Name")
        university_name = st.text_input("University Name")

        col1, col2 = st.columns(2)

        with col1:
            qualification = st.text_input("Qualification")

        with col2:
            specialization = st.text_input("Specialization")

        st.markdown("### Apprenticeship Information")

        department_label = st.selectbox(
            "Department *",
            list(department_options.keys())
        )

        supervisor_label = st.selectbox(
            "Supervisor",
            ["None"] + list(supervisor_options.keys())
        )

        col1, col2 = st.columns(2)

        with col1:
            start_date = st.date_input(
                "Apprenticeship Start Date *",
                value=date.today()
            )

        with col2:
            end_date = st.date_input(
                "Apprenticeship End Date *",
                value=date(date.today().year + 1, date.today().month,
                           min(date.today().day, 28))
            )

        submitted = st.form_submit_button(
            "Register Apprentice",
            use_container_width=True
        )

    if submitted:
        if not apprentice_id.strip() or not full_name.strip() or not email.strip():
            st.error("Please complete all required account and personal fields.")

        elif "@" not in email or "." not in email:
            st.error("Enter a valid email address.")

        elif end_date < start_date:
            st.error("End date cannot be earlier than start date.")

        elif not st.session_state.get("access_token"):
            st.error("Your session has expired. Please log in again.")

        else:
            supervisor_id = (
                supervisor_options.get(supervisor_label)
                if supervisor_label != "None"
                else None
            )

            payload = {
                "apprentice_id": apprentice_id.strip().upper(),
                "full_name": full_name.strip(),
                "email": email.strip().lower(),
                "department_id": department_options[department_label],
                "apprenticeship_start_date": start_date.isoformat(),
                "apprenticeship_end_date": end_date.isoformat(),
                "date_of_birth": dob.isoformat() if dob else None,
                "gender": None if gender == "Not specified" else gender,
                "phone": phone.strip() or None,
                "alternate_phone": alternate_phone.strip() or None,
                "address": address.strip() or None,
                "city": city.strip() or None,
                "state": state.strip() or None,
                "postal_code": postal_code.strip() or None,
                "college_name": college_name.strip() or None,
                "university_name": university_name.strip() or None,
                "qualification": qualification.strip() or None,
                "specialization": specialization.strip() or None,
                "supervisor_user_id": supervisor_id,
            }

            headers = {
                "apikey": SUPABASE_ANON_KEY,
                "Authorization": (
                    f"Bearer {st.session_state.access_token}"
                ),
                "Content-Type": "application/json",
            }

            try:
                with st.spinner("Registering apprentice..."):
                    response = requests.post(
                        REGISTER_FUNCTION,
                        headers=headers,
                        json=payload,
                        timeout=30
                    )

                try:
                    result = response.json()
                except ValueError:
                    result = {}

                if response.status_code in (200, 201):
                    temporary_password = result.get("temporary_password")

                    if temporary_password:
                        st.session_state["new_apprentice_password"] = (
                            temporary_password
                        )
                        st.session_state["show_new_apprentice_password"] = True

                    st.success("Apprentice registered successfully.")

                else:
                    st.error(
                        result.get("error", "Apprentice registration failed.")
                    )

            except requests.RequestException:
                st.error(
                    "Unable to contact the registration service. Try again."
                )

    # Display the generated password only after successful registration.
    if st.session_state.get("show_new_apprentice_password"):
        st.warning(
            "Copy this temporary password now. It will not be shown again "
            "after you dismiss this section."
        )

        password = st.session_state.get("new_apprentice_password", "")
        st.code(password)

        if st.button("I have securely copied the temporary password"):
            st.session_state.pop("new_apprentice_password", None)
            st.session_state.pop("show_new_apprentice_password", None)
            st.rerun()

    # ==========================================
    # APPRENTICE DIRECTORY
    # ==========================================

    st.divider()
    st.subheader("Apprentice Directory")

    st.caption("Search and view registered apprentice records.")

    try:
        profile_result = (
            supabase.table("apprentice_profiles")
            .select(
                "id, apprentice_code, full_name, department_id, "
                "qualification, specialization, city, "
                "apprenticeship_start_date, apprenticeship_end_date, "
                "profile_status"
            )
            .order("full_name")
            .execute()
        )

        profiles = profile_result.data or []

        department_result = (
            supabase.table("departments")
            .select("id, department_name, department_code")
            .execute()
        )

        department_map = {
            d["id"]: d["department_name"]
            for d in (department_result.data or [])
        }

        if not profiles:
            st.info("No apprentice records found.")
        else:
            directory = []

            for profile in profiles:
                directory.append({
                    "Profile ID": profile["id"],
                    "Apprentice ID": profile["apprentice_code"],
                    "Full Name": profile["full_name"],
                    "Department": department_map.get(
                        profile.get("department_id"), "Not assigned"
                    ),
                    "Qualification": profile.get("qualification") or "-",
                    "Specialization": profile.get("specialization") or "-",
                    "City": profile.get("city") or "-",
                    "Start Date": profile.get(
                        "apprenticeship_start_date"
                    ),
                    "End Date": profile.get(
                        "apprenticeship_end_date"
                    ),
                    "Status": profile.get("profile_status"),
                })

            search_term = st.text_input(
                "Search by Apprentice ID or Name",
                placeholder="Enter Apprentice ID or apprentice name..."
            )

            department_filter = st.selectbox(
                "Filter by Department",
                ["All Departments"] + sorted(set(
                    row["Department"] for row in directory
                ))
            )

            status_filter = st.selectbox(
                "Filter by Status",
                ["All Statuses", "active", "completed", "terminated"]
            )

            filtered_directory = directory

            if search_term.strip():
                term = search_term.strip().lower()
                filtered_directory = [
                    row for row in filtered_directory
                    if term in row["Apprentice ID"].lower()
                    or term in row["Full Name"].lower()
                ]

            if department_filter != "All Departments":
                filtered_directory = [
                    row for row in filtered_directory
                    if row["Department"] == department_filter
                ]

            if status_filter != "All Statuses":
                filtered_directory = [
                    row for row in filtered_directory
                    if row["Status"] == status_filter
                ]

            st.write(
                f"**Records found: {len(filtered_directory)}**"
            )

            st.dataframe(
                filtered_directory,
                use_container_width=True,
                hide_index=True
            )

            # ==========================================
            # EDIT APPRENTICE
            # ==========================================

            st.divider()
            st.subheader("Edit Apprentice Details")

            profile_options = {
                f"{p['apprentice_code']} - {p['full_name']}": p["id"]
                for p in profiles
            }

            selected_apprentice = st.selectbox(
                "Select Apprentice to Edit",
                list(profile_options.keys()),
                key="edit_apprentice_selector"
            )

            selected_profile_id = profile_options[selected_apprentice]

            selected_result = (
                supabase.table("apprentice_profiles")
                .select("*")
                .eq("id", selected_profile_id)
                .single()
                .execute()
            )
            selected_profile = selected_result.data

            account_result = (
                supabase.table("users")
                .select("id, username, role, is_active")
                .eq("id", selected_profile["user_id"])
                .single()
                .execute()
            )
            account = account_result.data

            st.markdown("### Account Information")
            col1, col2 = st.columns(2)

            with col1:
                st.text_input(
                    "Apprentice ID",
                    value=selected_profile["apprentice_code"],
                    disabled=True
                )

            with col2:
                st.text_input(
                    "Username",
                    value=account["username"],
                    disabled=True
                )

            st.info(
                "Registered email is managed by Supabase Authentication "
                "and cannot be changed through this form."
            )

            def edit_date(value):
                return date.fromisoformat(value) if value else None

            st.markdown("### Personal Information")

            with st.form("edit_apprentice_form"):
                full_name_edit = st.text_input(
                    "Full Name *",
                    value=selected_profile.get("full_name") or ""
                )

                col1, col2 = st.columns(2)

                with col1:
                    dob_edit = st.date_input(
                        "Date of Birth",
                        value=edit_date(selected_profile.get("date_of_birth")),
                        min_value=date(1950, 1, 1),
                        max_value=date.today()
                    )

                    gender_options = [
                        "Not specified", "Male", "Female", "Other"
                    ]
                    current_gender = selected_profile.get("gender")
                    gender_value = (
                        current_gender
                        if current_gender in gender_options
                        else "Not specified"
                    )

                    gender_edit = st.selectbox(
                        "Gender",
                        gender_options,
                        index=gender_options.index(gender_value)
                    )

                    phone_edit = st.text_input(
                        "Phone Number",
                        value=selected_profile.get("phone") or ""
                    )

                with col2:
                    alternate_phone_edit = st.text_input(
                        "Alternate Phone Number",
                        value=selected_profile.get("alternate_phone") or ""
                    )

                    city_edit = st.text_input(
                        "City",
                        value=selected_profile.get("city") or ""
                    )

                    state_edit = st.text_input(
                        "State",
                        value=selected_profile.get("state") or ""
                    )

                address_edit = st.text_area(
                    "Address",
                    value=selected_profile.get("address") or ""
                )

                postal_code_edit = st.text_input(
                    "Postal Code",
                    value=selected_profile.get("postal_code") or ""
                )

                st.markdown("### Educational Information")

                college_edit = st.text_input(
                    "College Name",
                    value=selected_profile.get("college_name") or ""
                )

                university_edit = st.text_input(
                    "University Name",
                    value=selected_profile.get("university_name") or ""
                )

                col1, col2 = st.columns(2)

                with col1:
                    qualification_edit = st.text_input(
                        "Qualification",
                        value=selected_profile.get("qualification") or ""
                    )

                with col2:
                    specialization_edit = st.text_input(
                        "Specialization",
                        value=selected_profile.get("specialization") or ""
                    )

                st.markdown("### Department and Supervisor")

                all_departments = (
                    supabase.table("departments")
                    .select("id, department_name, department_code")
                    .order("department_name")
                    .execute()
                    .data or []
                )

                department_options_edit = {
                    f"{d['department_name']} ({d['department_code']})": d["id"]
                    for d in all_departments
                }
                current_department_id = selected_profile.get("department_id")
                department_labels = list(department_options_edit.keys())

                current_department_label = next(
                    (
                        label for label, dept_id in department_options_edit.items()
                        if dept_id == current_department_id
                    ),
                    None
                )

                department_edit = st.selectbox(
                    "Department",
                    ["Not assigned"] + department_labels,
                    index=(
                        department_labels.index(current_department_label) + 1
                        if current_department_label else 0
                    )
                )

                supervisor_result_edit = (
                    supabase.table("users")
                    .select("id, username, role")
                    .in_("role", ["hr_admin", "management"])
                    .eq("is_active", True)
                    .order("username")
                    .execute()
                )
                supervisor_list = supervisor_result_edit.data or []

                supervisor_options_edit = {
                    f"{s['username']} ({s['role']})": s["id"]
                    for s in supervisor_list
                }
                current_supervisor_id = selected_profile.get("supervisor_user_id")
                supervisor_labels = list(supervisor_options_edit.keys())

                current_supervisor_label = next(
                    (
                        label for label, supervisor_id
                        in supervisor_options_edit.items()
                        if supervisor_id == current_supervisor_id
                    ),
                    None
                )

                supervisor_edit = st.selectbox(
                    "Supervisor",
                    ["None"] + supervisor_labels,
                    index=(
                        supervisor_labels.index(current_supervisor_label) + 1
                        if current_supervisor_label else 0
                    )
                )

                st.markdown("### Apprenticeship Information")
                col1, col2 = st.columns(2)

                with col1:
                    start_date_edit = st.date_input(
                        "Apprenticeship Start Date *",
                        value=edit_date(
                            selected_profile.get("apprenticeship_start_date")
                        )
                    )

                with col2:
                    end_date_edit = st.date_input(
                        "Apprenticeship End Date *",
                        value=edit_date(
                            selected_profile.get("apprenticeship_end_date")
                        )
                    )

                status_options = ["active", "completed", "terminated"]
                current_status = selected_profile.get("profile_status", "active")

                profile_status_edit = st.selectbox(
                    "Profile Status",
                    status_options,
                    index=(
                        status_options.index(current_status)
                        if current_status in status_options else 0
                    )
                )

                st.markdown("### Account Access")
                account_active_edit = st.selectbox(
                    "Account Status",
                    ["Active", "Inactive"],
                    index=0 if account["is_active"] else 1
                )

                save_changes = st.form_submit_button(
                    "Save Apprentice Changes",
                    use_container_width=True
                )

            if save_changes:
                if not full_name_edit.strip():
                    st.error("Full Name is required.")

                elif not start_date_edit or not end_date_edit:
                    st.error("Apprenticeship dates are required.")

                elif end_date_edit < start_date_edit:
                    st.error("End date cannot be earlier than start date.")

                elif not st.session_state.get("access_token"):
                    st.error("Your session has expired. Please log in again.")

                else:
                    department_id_edit = (
                        department_options_edit.get(department_edit)
                        if department_edit != "Not assigned"
                        else None
                    )
                    supervisor_id_edit = (
                        supervisor_options_edit.get(supervisor_edit)
                        if supervisor_edit != "None"
                        else None
                    )

                    rpc_payload = {
                        "p_profile_id": selected_profile_id,
                        "p_full_name": full_name_edit.strip(),
                        "p_date_of_birth": (
                            dob_edit.isoformat() if dob_edit else None
                        ),
                        "p_gender": (
                            None if gender_edit == "Not specified" else gender_edit
                        ),
                        "p_phone": phone_edit.strip() or None,
                        "p_alternate_phone": alternate_phone_edit.strip() or None,
                        "p_address": address_edit.strip() or None,
                        "p_city": city_edit.strip() or None,
                        "p_state": state_edit.strip() or None,
                        "p_postal_code": postal_code_edit.strip() or None,
                        "p_college_name": college_edit.strip() or None,
                        "p_university_name": university_edit.strip() or None,
                        "p_qualification": qualification_edit.strip() or None,
                        "p_specialization": specialization_edit.strip() or None,
                        "p_department_id": department_id_edit,
                        "p_supervisor_user_id": supervisor_id_edit,
                        "p_apprenticeship_start_date": start_date_edit.isoformat(),
                        "p_apprenticeship_end_date": end_date_edit.isoformat(),
                        "p_profile_status": profile_status_edit,
                        "p_is_active": account_active_edit == "Active"
                    }

                    try:
                        with st.spinner("Updating apprentice details..."):
                            supabase.rpc(
                                "hr_update_apprentice",
                                rpc_payload
                            ).execute()

                        st.success("Apprentice details updated successfully.")
                        st.rerun()

                    except Exception as error:
                        st.error("Unable to update apprentice details.")
                        st.caption(str(error))

    except Exception as error:
        st.error("Unable to load the Apprentice Directory.")
        st.caption(str(error))
