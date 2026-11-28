
"""Apprentice360 - HR Notice Management."""

import streamlit as st
import pandas as pd

from datetime import datetime, date, time, timezone

from services.notice_service import (
    get_notices,
    create_notice,
    update_notice,
    archive_notice,
    NoticeServiceError,
)


def render_hr_notices(supabase, user):

    st.title("📢 Notice Management")
    st.caption("Create, publish and manage Apprentice360 announcements.")

    user_id = user.get("id")

    tab_create, tab_manage = st.tabs([
        "Create Notice",
        "Manage Notices",
    ])

    # =================================================
    # CREATE NOTICE
    # =================================================

    with tab_create:

        st.subheader("Create a New Notice")

        with st.form("create_notice_form"):

            title = st.text_input("Notice Title")

            content = st.text_area(
                "Notice Content",
                height=180,
            )

            col1, col2 = st.columns(2)

            with col1:
                category = st.selectbox(
                    "Category",
                    [
                        "General",
                        "HR",
                        "Attendance",
                        "Leave",
                        "Training",
                        "Holiday",
                        "Important Announcement",
                    ],
                )

                priority = st.selectbox(
                    "Priority",
                    ["low", "normal", "high", "urgent"],
                    index=1,
                )

            with col2:
                audience = st.selectbox(
                    "Target Audience",
                    [
                        "all",
                        "apprentice",
                        "hr_admin",
                        "management",
                    ],
                    format_func=lambda value: value.replace(
                        "_", " "
                    ).title(),
                )

                status = st.selectbox(
                    "Notice Status",
                    ["draft", "published"],
                )

            st.markdown("**Publication Schedule**")

            col3, col4 = st.columns(2)

            with col3:
                publish_date = st.date_input(
                    "Publish Date",
                    value=date.today(),
                )

                publish_time = st.time_input(
                    "Publish Time",
                    value=time(9, 0),
                )

            with col4:
                enable_expiry = st.checkbox(
                    "Set an expiry date"
                )

                expiry_date = None

                if enable_expiry:
                    expiry_date = st.date_input(
                        "Expiry Date",
                        value=date.today(),
                    )

            submitted = st.form_submit_button(
                "Create Notice",
                type="primary",
                use_container_width=True,
            )

        if submitted:

            if not title.strip() or not content.strip():
                st.error("Please enter the title and content.")

            else:
                publish_at = datetime.combine(
                    publish_date,
                    publish_time,
                ).replace(tzinfo=timezone.utc)

                expires_at = None

                if enable_expiry and expiry_date:
                    expires_at = datetime.combine(
                        expiry_date,
                        time(23, 59, 59),
                    ).replace(tzinfo=timezone.utc)

                if expires_at and expires_at <= publish_at:
                    st.error(
                        "Expiry must be later than publication time."
                    )

                else:
                    try:
                        with st.spinner("Creating notice..."):
                            result = create_notice(
                                supabase=supabase,
                                user_id=user_id,
                                title=title,
                                content=content,
                                category=category,
                                priority=priority,
                                audience=audience,
                                publish_at=publish_at.isoformat(),
                                expires_at=(
                                    expires_at.isoformat()
                                    if expires_at else None
                                ),
                                status=status,
                            )

                        st.success(
                            f"Notice #{result['id']} created successfully."
                        )

                        st.rerun()

                    except NoticeServiceError as exc:
                        st.error(str(exc))

    # =================================================
    # MANAGE NOTICES
    # =================================================

    with tab_manage:

        st.subheader("Existing Notices")

        status_filter = st.selectbox(
            "Filter by Status",
            ["All", "draft", "published", "archived"],
        )

        try:
            notices = get_notices(
                supabase,
                include_all=True,
            )

            if status_filter != "All":
                notices = [
                    notice for notice in notices
                    if notice.get("status") == status_filter
                ]

            if not notices:
                st.info("No notices found.")
            else:

                summary_col1, summary_col2, summary_col3 = (
                    st.columns(3)
                )

                summary_col1.metric("Total Notices", len(notices))

                summary_col2.metric(
                    "Published",
                    sum(
                        1 for n in notices
                        if n.get("status") == "published"
                    ),
                )

                summary_col3.metric(
                    "Drafts",
                    sum(
                        1 for n in notices
                        if n.get("status") == "draft"
                    ),
                )

                rows = []

                for notice in notices:
                    rows.append({
                        "ID": notice["id"],
                        "Title": notice["title"],
                        "Category": notice["category"],
                        "Priority": notice["priority"],
                        "Audience": notice["audience"],
                        "Status": notice["status"],
                        "Publish Date": notice["publish_at"],
                    })

                st.dataframe(
                    pd.DataFrame(rows),
                    use_container_width=True,
                    hide_index=True,
                )

                st.divider()

                notice_options = {
                    f"#{n['id']} - {n['title']}": n
                    for n in notices
                }

                selected_label = st.selectbox(
                    "Select Notice",
                    list(notice_options.keys()),
                )

                selected = notice_options[selected_label]

                st.markdown(f"### {selected['title']}")
                st.write(selected["content"])

                st.caption(
                    f"Priority: {selected['priority']} | "
                    f"Audience: {selected['audience']} | "
                    f"Status: {selected['status']}"
                )

                with st.expander("Edit Selected Notice"):

                    with st.form(
                        f"edit_notice_{selected['id']}"
                    ):

                        edit_title = st.text_input(
                            "Title",
                            value=selected["title"],
                        )

                        edit_content = st.text_area(
                            "Content",
                            value=selected["content"],
                            height=150,
                        )

                        edit_priority = st.selectbox(
                            "Priority",
                            ["low", "normal", "high", "urgent"],
                            index=[
                                "low", "normal", "high", "urgent"
                            ].index(selected["priority"]),
                        )

                        edit_audience = st.selectbox(
                            "Audience",
                            [
                                "all",
                                "apprentice",
                                "hr_admin",
                                "management",
                            ],
                            index=[
                                "all",
                                "apprentice",
                                "hr_admin",
                                "management",
                            ].index(selected["audience"]),
                        )

                        edit_status = st.selectbox(
                            "Status",
                            ["draft", "published", "archived"],
                            index=[
                                "draft", "published", "archived"
                            ].index(selected["status"]),
                        )

                        save_edit = st.form_submit_button(
                            "Save Changes",
                            use_container_width=True,
                        )

                    if save_edit:

                        try:
                            update_notice(
                                supabase,
                                user_id,
                                selected["id"],
                                {
                                    "title": edit_title,
                                    "content": edit_content,
                                    "priority": edit_priority,
                                    "audience": edit_audience,
                                    "status": edit_status,
                                },
                            )

                            st.success("Notice updated successfully.")
                            st.rerun()

                        except NoticeServiceError as exc:
                            st.error(str(exc))

                if selected["status"] != "archived":

                    if st.button(
                        "Archive Selected Notice",
                        type="secondary",
                    ):
                        try:
                            archive_notice(
                                supabase,
                                user_id,
                                selected["id"],
                            )

                            st.success("Notice archived successfully.")
                            st.rerun()

                        except NoticeServiceError as exc:
                            st.error(str(exc))

        except NoticeServiceError as exc:
            st.error(str(exc))
