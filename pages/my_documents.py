"""
Apprentice360 - My Documents page.

Apprentices can upload medical certificates for their pending medical leave
applications and view the verification status of their own documents.
"""

import streamlit as st

from services.document_service import (
    DocumentServiceError,
    create_my_document_signed_url,
    get_my_documents,
    get_pending_medical_applications,
    upload_medical_certificate,
)


def _format_bytes(size: int) -> str:
    return f"{size / 1024:.1f} KB" if size < 1024 * 1024 else f"{size / (1024 * 1024):.2f} MB"


def render_my_documents(supabase, user: dict) -> None:
    user_id = user.get("id")
    if not user_id:
        st.error("Your login session is missing a user ID. Please log in again.")
        return

    st.title("📄 My Documents")
    st.caption("Upload and track medical certificates linked to your leave applications.")

    st.subheader("Upload a medical certificate")

    try:
        applications = get_pending_medical_applications(supabase)
    except DocumentServiceError as exc:
        st.error(str(exc))
        applications = []

    if not applications:
        st.info(
            "You do not currently have a pending medical leave application. "
            "Submit a medical leave application first, then upload its certificate."
        )
    else:
        application_options = {
            (
                f"Application #{item['id']} | "
                f"{item.get('start_date')} to {item.get('end_date')} | "
                f"{item.get('total_days')} day(s)"
            ): item["id"]
            for item in applications
        }

        selected_label = st.selectbox(
            "Select medical leave application",
            options=list(application_options.keys()),
            key="medical_certificate_application",
        )
        selected_application_id = application_options[selected_label]

        uploaded_file = st.file_uploader(
            "Choose medical certificate",
            type=["pdf", "jpg", "jpeg", "png"],
            accept_multiple_files=False,
            help="PDF, JPG or PNG. Maximum file size: 5 MB.",
            key="medical_certificate_file",
        )

        if uploaded_file:
            st.caption(
                f"Selected: {uploaded_file.name} "
                f"({ _format_bytes(uploaded_file.size) })"
            )

        if st.button(
            "Upload Medical Certificate",
            type="primary",
            disabled=uploaded_file is None,
            use_container_width=True,
        ):
            try:
                with st.spinner("Uploading your certificate securely..."):
                    result = upload_medical_certificate(
                        supabase=supabase,
                        user_id=user_id,
                        leave_application_id=selected_application_id,
                        uploaded_file=uploaded_file,
                    )
                st.success(
                    f"Certificate uploaded successfully. Document ID: {result['id']}"
                )
                st.rerun()
            except DocumentServiceError as exc:
                st.error(str(exc))

    st.divider()
    st.subheader("My uploaded documents")

    try:
        documents = get_my_documents(supabase, user_id)
    except DocumentServiceError as exc:
        st.error(str(exc))
        return

    if not documents:
        st.info("You have not uploaded any documents yet.")
        return

    for document in documents:
        with st.container(border=True):
            col1, col2 = st.columns([3, 1])

            with col1:
                st.markdown(f"**{document.get('original_filename', 'Document')}**")
                st.caption(
                    f"Document #{document['id']} · "
                    f"Leave application #{document.get('leave_application_id')}"
                )
                st.caption(
                    f"{_format_bytes(document.get('file_size') or 0)} · "
                    f"Uploaded: {document.get('uploaded_at', 'Unknown')}"
                )

            with col2:
                verification = document.get("verification_status", "pending")
                if verification == "verified":
                    st.success("Verified")
                elif verification == "rejected":
                    st.error("Rejected")
                else:
                    st.warning("Pending review")

            comment = document.get("verification_comment")
            if comment:
                st.info(f"HR comment: {comment}")

            # Resolve storage_path only after confirming the database row
            # belongs to this user through the authenticated SELECT policy.
            # The service additionally checks the UUID folder prefix.
            try:
                row = (
                    supabase.table("documents")
                    .select("storage_path")
                    .eq("id", document["id"])
                    .eq("owner_user_id", user_id)
                    .maybe_single()
                    .execute()
                )
                storage_path = (row.data or {}).get("storage_path")
                if storage_path:
                    signed_url = create_my_document_signed_url(
                        supabase, user_id, storage_path, expires_in=60
                    )
                    st.link_button(
                        "Open document (secure link)",
                        signed_url,
                        use_container_width=False,
                    )
            except Exception:
                st.caption("A secure preview link could not be generated.")
