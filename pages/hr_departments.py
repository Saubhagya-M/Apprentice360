
import streamlit as st

from services.department_service import (
    get_departments,
    create_department,
    update_department,
    set_department_status
)


def render_hr_departments(supabase, user):

    st.title("Department Management")
    st.caption("Create, manage and maintain apprenticeship departments.")

    # Fetch departments
    try:
        departments = get_departments(supabase)
    except Exception as e:
        st.error(f"Unable to load departments: {e}")
        return

    # Dashboard metrics
    total_departments = len(departments)
    active_departments = sum(
        1 for d in departments if d["is_active"]
    )
    inactive_departments = total_departments - active_departments

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Departments", total_departments)
    col2.metric("Active Departments", active_departments)
    col3.metric("Inactive Departments", inactive_departments)

    st.divider()

    tab1, tab2 = st.tabs([
        "Add Department",
        "Manage Departments"
    ])

    # --------------------------------
    # ADD DEPARTMENT
    # --------------------------------
    with tab1:

        st.subheader("Create New Department")

        with st.form("create_department_form"):

            department_code = st.text_input(
                "Department Code",
                placeholder="Example: IT"
            )

            department_name = st.text_input(
                "Department Name",
                placeholder="Example: Information Technology"
            )

            location = st.text_input(
                "Department Location",
                placeholder="Example: Administrative Building"
            )

            description = st.text_area(
                "Department Description"
            )

            # Optional department head
            head_options = []
            try:
                users_response = (
                    supabase.table("users")
                    .select("id, username, role")
                    .eq("is_active", True)
                    .order("username")
                    .execute()
                )
                head_options = users_response.data or []
            except Exception:
                st.warning(
                    "Unable to load department head options. "
                    "You can create the department without assigning a head."
                )

            head_labels = {
                None: "Not assigned"
            }

            for person in head_options:
                head_labels[person["id"]] = (
                    f'{person["username"]} ({person["role"]})'
                )

            head_ids = [None] + [
                person["id"] for person in head_options
            ]

            selected_head = st.selectbox(
                "Department Head (Optional)",
                options=head_ids,
                format_func=lambda x: head_labels.get(x, "Unknown")
            )

            submitted = st.form_submit_button(
                "Create Department",
                type="primary"
            )

            if submitted:

                if not department_code.strip():
                    st.error("Department code is required.")

                elif not department_name.strip():
                    st.error("Department name is required.")

                else:
                    try:
                        result = create_department(
                            supabase=supabase,
                            department_code=department_code,
                            department_name=department_name,
                            description=description,
                            location=location,
                            head_user_id=selected_head
                        )

                        if result:
                            st.success(
                                f"Department '{department_name}' created successfully."
                            )
                            st.rerun()
                        else:
                            st.error("Department creation returned no record.")

                    except Exception as e:
                        st.error(f"Department creation failed: {e}")

    # --------------------------------
    # MANAGE DEPARTMENTS
    # --------------------------------
    with tab2:

        st.subheader("Existing Departments")

        search = st.text_input(
            "Search Department",
            placeholder="Search by code or name"
        )

        status_filter = st.selectbox(
            "Department Status",
            ["All", "Active", "Inactive"]
        )

        filtered_departments = departments

        if search:
            search_lower = search.lower()
            filtered_departments = [
                d for d in filtered_departments
                if search_lower in d["department_code"].lower()
                or search_lower in d["department_name"].lower()
            ]

        if status_filter == "Active":
            filtered_departments = [
                d for d in filtered_departments if d["is_active"]
            ]

        elif status_filter == "Inactive":
            filtered_departments = [
                d for d in filtered_departments if not d["is_active"]
            ]

        if not filtered_departments:
            st.info("No departments found.")

        for department in filtered_departments:

            with st.expander(
                f'{department["department_code"]} - '
                f'{department["department_name"]}'
            ):

                st.write(
                    "**Status:**",
                    "Active" if department["is_active"] else "Inactive"
                )

                st.write(
                    "**Location:**",
                    department.get("location") or "Not specified"
                )

                st.write(
                    "**Description:**",
                    department.get("description") or "Not specified"
                )

                # Load assigned department head
                head_id = department.get("head_user_id")

                if head_id:
                    try:
                        head_response = (
                            supabase.table("users")
                            .select("username, role")
                            .eq("id", head_id)
                            .limit(1)
                            .execute()
                        )

                        if head_response.data:
                            head = head_response.data[0]
                            st.write(
                                "**Department Head:**",
                                f'{head["username"]} ({head["role"]})'
                            )
                        else:
                            st.write("**Department Head:** Not available")

                    except Exception:
                        st.write("**Department Head:** Unable to load")

                else:
                    st.write("**Department Head:** Not assigned")

                st.divider()

                # Edit department
                with st.form(
                    f'edit_department_{department["id"]}'
                ):

                    st.markdown("**Edit Department Details**")

                    new_code = st.text_input(
                        "Department Code",
                        value=department["department_code"],
                        key=f'code_{department["id"]}'
                    )

                    new_name = st.text_input(
                        "Department Name",
                        value=department["department_name"],
                        key=f'name_{department["id"]}'
                    )

                    new_location = st.text_input(
                        "Location",
                        value=department.get("location") or "",
                        key=f'location_{department["id"]}'
                    )

                    new_description = st.text_area(
                        "Description",
                        value=department.get("description") or "",
                        key=f'description_{department["id"]}'
                    )

                    new_head = st.selectbox(
                        "Department Head",
                        options=head_ids,
                        index=(
                            head_ids.index(head_id)
                            if head_id in head_ids else 0
                        ),
                        format_func=lambda x: head_labels.get(
                            x, "Unknown"
                        ),
                        key=f'head_{department["id"]}'
                    )

                    update_clicked = st.form_submit_button(
                        "Save Changes"
                    )

                    if update_clicked:

                        if not new_code.strip() or not new_name.strip():
                            st.error(
                                "Department code and name are required."
                            )
                        else:
                            try:
                                result = update_department(
                                    supabase=supabase,
                                    department_id=department["id"],
                                    department_code=new_code,
                                    department_name=new_name,
                                    description=new_description,
                                    location=new_location,
                                    head_user_id=new_head
                                )

                                if result:
                                    st.success(
                                        "Department updated successfully."
                                    )
                                    st.rerun()
                                else:
                                    st.error("No department was updated.")

                            except Exception as e:
                                st.error(f"Update failed: {e}")

                # Activate / deactivate
                if department["is_active"]:

                    if st.button(
                        "Deactivate Department",
                        key=f'deactivate_{department["id"]}'
                    ):
                        try:
                            set_department_status(
                                supabase,
                                department["id"],
                                False
                            )
                            st.success("Department deactivated.")
                            st.rerun()

                        except Exception as e:
                            st.error(f"Unable to deactivate: {e}")

                else:

                    if st.button(
                        "Activate Department",
                        key=f'activate_{department["id"]}'
                    ):
                        try:
                            set_department_status(
                                supabase,
                                department["id"],
                                True
                            )
                            st.success("Department activated.")
                            st.rerun()

                        except Exception as e:
                            st.error(f"Unable to activate: {e}")
