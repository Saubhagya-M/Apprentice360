
"""Apprentice360 - Apprentice Notice Board."""

import streamlit as st
from datetime import datetime, timezone

from services.notice_service import (
    get_notices,
    NoticeServiceError,
)


def render_notices(supabase, user):

    st.title("📢 Notice Board")
    st.caption("Official announcements from HR and management.")

    try:
        with st.spinner("Loading notices..."):
            notices = get_notices(
                supabase,
                include_all=False,
            )

        # RLS handles audience, publication date,
        # expiry date, department and authorization.

        if not notices:
            st.info("There are currently no published notices for you.")
            return

        # Additional defensive filtering for visible notices.
        now = datetime.now(timezone.utc)

        visible_notices = []

        for notice in notices:
            if notice.get("status") != "published":
                continue

            publish_at = datetime.fromisoformat(
                notice["publish_at"].replace("Z", "+00:00")
            )

            if publish_at > now:
                continue

            expiry = notice.get("expires_at")

            if expiry:
                expiry_at = datetime.fromisoformat(
                    expiry.replace("Z", "+00:00")
                )

                if expiry_at <= now:
                    continue

            visible_notices.append(notice)

        # Summary
        col1, col2, col3 = st.columns(3)

        col1.metric("Available Notices", len(visible_notices))

        urgent_count = sum(
            1 for n in visible_notices
            if n.get("priority") == "urgent"
        )

        high_count = sum(
            1 for n in visible_notices
            if n.get("priority") == "high"
        )

        col2.metric("Urgent", urgent_count)
        col3.metric("High Priority", high_count)

        st.divider()

        # Filters
        filter_col1, filter_col2 = st.columns(2)

        categories = sorted({
            n.get("category", "General")
            for n in visible_notices
        })

        with filter_col1:
            selected_category = st.selectbox(
                "Filter by Category",
                ["All"] + categories,
            )

        with filter_col2:
            selected_priority = st.selectbox(
                "Filter by Priority",
                ["All", "urgent", "high", "normal", "low"],
            )

        filtered = visible_notices

        if selected_category != "All":
            filtered = [
                n for n in filtered
                if n.get("category") == selected_category
            ]

        if selected_priority != "All":
            filtered = [
                n for n in filtered
                if n.get("priority") == selected_priority
            ]

        st.divider()

        if not filtered:
            st.info("No notices match your selected filters.")
            return

        # Notice cards
        for notice in filtered:

            priority = notice.get("priority", "normal").upper()

            with st.container(border=True):

                st.subheader(notice["title"])

                col_a, col_b = st.columns(2)

                with col_a:
                    st.caption(
                        f"Category: {notice.get('category', 'General')}"
                    )

                with col_b:
                    st.caption(f"Priority: {priority}")

                publish_at = datetime.fromisoformat(
                    notice["publish_at"].replace("Z", "+00:00")
                )

                st.caption(
                    "Published: "
                    + publish_at.astimezone().strftime(
                        "%d %b %Y, %I:%M %p"
                    )
                )

                st.write(notice["content"])

                expiry = notice.get("expires_at")

                if expiry:
                    expiry_at = datetime.fromisoformat(
                        expiry.replace("Z", "+00:00")
                    )

                    st.caption(
                        "Expires: "
                        + expiry_at.astimezone().strftime(
                            "%d %b %Y, %I:%M %p"
                        )
                    )

    except NoticeServiceError as exc:
        st.error(str(exc))

    except Exception as exc:
        st.error(f"Unable to display notices: {exc}")
