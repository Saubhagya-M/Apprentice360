
import streamlit as st
from services.notification_service import (
    get_notifications,
    get_unread_count,
    mark_notification_read,
    mark_all_notifications_read,
)

def render_my_notifications(supabase, user):
    # st.warning(f"DEBUG: Loaded notification page from: {__file__}")
    # st.info("DEBUG VERSION: CATEGORY AND STATUS FILTERS")
    st.title("My Notifications")
    st.caption("Stay updated with your apprenticeship activities.")

    user_id = user.get("id")

    if not user_id:
        st.error("Unable to identify the logged-in user.")
        return

    # Refresh notifications
    if st.button("Refresh Notifications"):
        st.rerun()

    try:
        unread_count = get_unread_count(supabase, user_id)
        notifications = get_notifications(supabase, user_id)

    except Exception as e:
        st.error(str(e))
        return

    col1, col2 = st.columns(2)

    col1.metric("Total Notifications", len(notifications))
    col2.metric("Unread Notifications", unread_count)
    
    if unread_count > 0:
        if st.button("Mark All as Read", type="primary"):
            try:
                updated_count = mark_all_notifications_read(supabase)

                st.success(
                    f"{updated_count} notification(s) marked as read."
                )
                st.rerun()

            except Exception as e:
                st.error(str(e))

    st.divider()


    if not notifications:
        st.info("You have no notifications yet.")
        return

    
    # Notification category and status filters
    filter_col1, filter_col2 = st.columns(2)

    with filter_col1:
        category_filter = st.selectbox(
            "Filter by Category",
            ["All", "Leave", "Documents", "Notices"],
            key="notification_category_filter"
        )

    with filter_col2:
        status_filter = st.selectbox(
            "Filter by Status",
            ["All", "Unread", "Read"],
            key="notification_status_filter"
        )

    filtered_notifications = notifications

    # Category filtering
    if category_filter == "Leave":
        filtered_notifications = [
            n for n in filtered_notifications
            if (n.get("notification_type") or "").startswith("leave_")
        ]

    elif category_filter == "Documents":
        filtered_notifications = [
            n for n in filtered_notifications
            if (n.get("notification_type") or "").startswith("document_")
        ]

    elif category_filter == "Notices":
        filtered_notifications = [
            n for n in filtered_notifications
            if (n.get("notification_type") or "").startswith("notice_")
        ]

    # Read status filtering
    if status_filter == "Unread":
        filtered_notifications = [
            n for n in filtered_notifications
            if not n.get("is_read", False)
        ]

    elif status_filter == "Read":
        filtered_notifications = [
            n for n in filtered_notifications
            if n.get("is_read", False)
        ]

    
    if not filtered_notifications:
        st.info("No notifications found for the selected filters.")
        return

    # Display notifications
    for notification in filtered_notifications:

        notification_id = notification["id"]
        is_read = notification.get("is_read", False)

        with st.container(border=True):

            col1, col2 = st.columns([5, 1])

            with col1:
                if not is_read:
                    st.markdown("🔵 **Unread**")
                else:
                    st.caption("Read")

                st.subheader(notification["title"])
                st.write(notification["message"])

                st.caption(
                    f"Type: {notification['notification_type']} "
                    f"| Date: {notification['created_at']}"
                )

            with col2:
                if not is_read:
                    if st.button(
                        "Mark Read",
                        key=f"read_{notification_id}"
                    ):
                        try:
                            success = mark_notification_read(
                                supabase, notification_id
                            )

                            if success:
                                st.success("Marked as read.")
                            else:
                                st.info(
                                    "Already read or notification unavailable."
                                )

                            st.rerun()

                        except Exception as e:
                            st.error(str(e))
