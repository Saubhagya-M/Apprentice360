"""
Apprentice360 - HR Document Verification.

HR administrators can list uploaded documents, open private files using
short-lived signed URLs, and review certificates through public.review_document.
"""

import streamlit as st


BUCKET_NAME = "apprentice-documents"


def _signed_url_for_hr(supabase, storage_path: str) -> str:
    if not storage_path:
        raise ValueError("Document storage path is missing.")

    response = supabase.storage.from_(BUCKET_NAME).create_signed_url(
        storage_path, 120
    )

    if isinstance(response, dict):
        url = response.get("signedURL") or response.get("signedUrl")
    else:
        url = getattr(response, "signed_url", None)

    if not url:
        raise ValueError("Supabase did not return a signed URL.")

    return url


def _load_documents(supabase, status_filter: str):
    query = (
        supabase.table("documents")
        .select(
            "id, owner_user_id, leave_application_id, document_type, "
            "original_filename, storage_path, mime_type, file_size, "
            "verification_status, verification_comment, uploaded_at"
        )
        .eq("status", "active")
        .order("uploaded_at", desc=True)
    )

    if status_filter != "All":
        query = query.eq("verification_status", status_filter.lower())

    response = query.execute()
    return response.data or []


def _load_apprentice_details(supabase, user_ids: list[str]) -> dict:
    unique_ids = list({uid for uid in user_ids if uid})
    if not unique_ids:
        return {}

    response = (
        supabase.table("apprentice_profiles")
        .select("user_id, full_name, apprentice_code, department_id")
        .in_("user_id", unique_ids)
        .execute()
    )
    return {row["user_id"]: row for row in (response.data or [])}


def render_hr_documents(supabase, user: dict) -> None:
    st.title("🔎 HR Document Verification")
    st.caption(
        "Review medical certificates uploaded by apprentices. "
        "Only HR administrators can change verification decisions."
    )

    # The UI check is supplementary. The database function is the authority.
    if st.session_state.get("role") != "hr_admin":
        st.error("You are not authorized to access this page.")
        return

    status_filter = st.selectbox(
        "Filter by verification status",
        ["All", "Pending", "Verified", "Rejected"],
        key="hr_document_status_filter",
    )

    try:
        documents = _load_documents(supabase, status_filter)
    except Exception as exc:
        st.error(f"Unable to load documents: {exc}")
        return

    pending_count = sum(
        1 for d in documents if d.get("verification_status") == "pending"
    )
    verified_count = sum(
        1 for d in documents if d.get("verification_status") == "verified"
    )
    rejected_count = sum(
        1 for d in documents if d.get("verification_status") == "rejected"
    )

    c1, c2, c3 = st.columns(3)
    c1.metric("Pending", pending_count)
    c2.metric("Verified", verified_count)
    c3.metric("Rejected", rejected_count)

    if not documents:
        st.info("No documents match this filter.")
        return

    try:
        apprentice_map = _load_apprentice_details(
            supabase, [d.get("owner_user_id") for d in documents]
        )
    except Exception as exc:
        st.warning(f"Apprentice details could not be loaded: {exc}")
        apprentice_map = {}

    st.divider()

    for document in documents:
        doc_id = document["id"]
        apprentice = apprentice_map.get(document.get("owner_user_id"), {})
        apprentice_name = apprentice.get("full_name", "Unknown apprentice")
        apprentice_code = apprentice.get("apprentice_code", "N/A")
        status = document.get("verification_status", "pending")

        with st.container(border=True):
            st.subheader(
                f"Document #{doc_id} — {document.get('original_filename', 'Certificate')}"
            )

            left, right = st.columns([3, 1])
            with left:
                st.write(f"**Apprentice:** {apprentice_name}")
                st.write(f"**Apprentice ID:** {apprentice_code}")
                st.write(
                    f"**Leave application:** "
                    f"#{document.get('leave_application_id') or 'Not linked'}"
                )
                st.write(f"**Document type:** {document.get('document_type')}")
                st.write(
                    f"**File size:** "
                    f"{(document.get('file_size') or 0) / 1024:.1f} KB"
                )
                st.caption(f"Uploaded: {document.get('uploaded_at', 'Unknown')}")

            with right:
                if status == "verified":
                    st.success("Verified")
                elif status == "rejected":
                    st.error("Rejected")
                else:
                    st.warning("Pending review")

            try:
                signed_url = _signed_url_for_hr(
                    supabase, document.get("storage_path")
                )
                st.link_button("Open certificate (secure link)", signed_url)
            except Exception as exc:
                st.error(f"Could not create secure document link: {exc}")

            previous_comment = document.get("verification_comment") or ""
            if previous_comment:
                st.info(f"Previous HR comment: {previous_comment}")

            if status == "pending":
                comment = st.text_area(
                    "HR review comment",
                    key=f"hr_document_comment_{doc_id}",
                    placeholder="Enter verification remarks (optional for approval)...",
                )

                col_verify, col_reject = st.columns(2)

                with col_verify:
                    verify_clicked = st.button(
                        "Verify certificate",
                        key=f"verify_document_{doc_id}",
                        type="primary",
                        use_container_width=True,
                    )

                with col_reject:
                    reject_clicked = st.button(
                        "Reject certificate",
                        key=f"reject_document_{doc_id}",
                        use_container_width=True,
                    )

                if verify_clicked or reject_clicked:
                    decision = "verified" if verify_clicked else "rejected"
                    if decision == "rejected" and not comment.strip():
                        st.warning("Please provide a reason before rejecting a certificate.")
                    else:
                        try:
                            supabase.rpc(
                                "review_document",
                                {
                                    "p_document_id": doc_id,
                                    "p_decision": decision,
                                    "p_comment": comment.strip() or None,
                                },
                            ).execute()
                            st.success(
                                f"Document #{doc_id} marked as {decision}."
                            )
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Document review failed: {exc}")
            else:
                st.caption("This document has already been reviewed.")
