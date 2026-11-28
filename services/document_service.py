"""
Apprentice360 document service.

Uploads medical certificates to the private Supabase Storage bucket and
stores metadata in public.documents using the authenticated Supabase client.
"""

from __future__ import annotations

import hashlib
import re
import uuid
from pathlib import Path
from typing import Any

BUCKET_NAME = "apprentice-documents"
MAX_FILE_SIZE = 5 * 1024 * 1024

ALLOWED_TYPES = {
    ".pdf": ("application/pdf",),
    ".jpg": ("image/jpeg",),
    ".jpeg": ("image/jpeg",),
    ".png": ("image/png",),
}


class DocumentServiceError(Exception):
    """Raised when a document operation fails."""


def _validate_file(filename: str, content: bytes, declared_type: str | None) -> tuple[str, str]:
    if not filename or not content:
        raise DocumentServiceError("Choose a non-empty certificate file.")

    extension = Path(filename).suffix.lower()
    if extension not in ALLOWED_TYPES:
        raise DocumentServiceError("Only PDF, JPG, JPEG and PNG files are allowed.")

    if len(content) > MAX_FILE_SIZE:
        raise DocumentServiceError("The certificate must be 5 MB or smaller.")

    # Check file signatures rather than trusting the browser-provided MIME type.
    if extension == ".pdf":
        valid_signature = content.startswith(b"%PDF-")
        mime_type = "application/pdf"
    elif extension in {".jpg", ".jpeg"}:
        valid_signature = content.startswith(b"\xff\xd8\xff")
        mime_type = "image/jpeg"
    else:
        valid_signature = content.startswith(b"\x89PNG\r\n\x1a\n")
        mime_type = "image/png"

    if not valid_signature:
        raise DocumentServiceError(
            "The file contents do not match the selected file type."
        )

    if declared_type and declared_type not in ALLOWED_TYPES[extension]:
        raise DocumentServiceError("The uploaded file has an unsupported MIME type.")

    return extension, mime_type


def get_pending_medical_applications(supabase: Any) -> list[dict]:
    """Return the logged-in apprentice's pending medical leave applications."""
    try:
        response = (
            supabase.table("leave_applications")
            .select(
                "id, leave_type, start_date, end_date, total_days, "
                "reason, status, submitted_at"
            )
            .eq("leave_type", "medical")
            .eq("status", "pending")
            .order("submitted_at", desc=True)
            .execute()
        )
        return response.data or []
    except Exception as exc:
        raise DocumentServiceError(
            f"Unable to retrieve pending medical applications: {exc}"
        ) from exc


def get_my_documents(supabase: Any, user_id: str) -> list[dict]:
    """List documents belonging to the authenticated user."""
    if not user_id:
        raise DocumentServiceError("User ID is required.")

    try:
        response = (
            supabase.table("documents")
            .select(
                "id, leave_application_id, document_type, original_filename, "
                "file_size, mime_type, status, verification_status, "
                "verification_comment, uploaded_at, verified_at"
            )
            .eq("owner_user_id", user_id)
            .order("uploaded_at", desc=True)
            .execute()
        )
        return response.data or []
    except Exception as exc:
        raise DocumentServiceError(
            f"Unable to retrieve your documents: {exc}"
        ) from exc


def upload_medical_certificate(
    supabase: Any,
    user_id: str,
    leave_application_id: int,
    uploaded_file: Any,
) -> dict:
    """
    Upload a medical certificate and insert its metadata.

    The Storage object is removed if inserting the database metadata fails.
    The authenticated Supabase client is used so Storage and table RLS apply.
    """
    if not user_id:
        raise DocumentServiceError("User ID is required.")
    if not leave_application_id:
        raise DocumentServiceError("Select a medical leave application.")

    filename = uploaded_file.name
    content = uploaded_file.getvalue()
    declared_type = getattr(uploaded_file, "type", None)
    extension, mime_type = _validate_file(filename, content, declared_type)

    # Confirm that the selected application belongs to this apprentice.
    # RLS must also restrict the leave_applications SELECT query to the owner.
    try:
        application_response = (
            supabase.table("leave_applications")
            .select("id, leave_type, status")
            .eq("id", int(leave_application_id))
            .eq("leave_type", "medical")
            .eq("status", "pending")
            .maybe_single()
            .execute()
        )
        application = application_response.data
    except Exception as exc:
        raise DocumentServiceError(
            f"Unable to validate the selected leave application: {exc}"
        ) from exc

    if not application:
        raise DocumentServiceError(
            "The selected medical leave application was not found, "
            "is not pending, or is not accessible to your account."
        )

    safe_extension = extension
    unique_filename = f"{uuid.uuid4().hex}{safe_extension}"
    storage_path = f"{user_id}/{int(leave_application_id)}/{unique_filename}"
    checksum = hashlib.sha256(content).hexdigest()

    storage_uploaded = False

    try:
        supabase.storage.from_(BUCKET_NAME).upload(
            path=storage_path,
            file=content,
            file_options={
                "content-type": mime_type,
                "upsert": "false",
            },
        )
        storage_uploaded = True

        metadata = {
            "owner_user_id": user_id,
            "uploaded_by_user_id": user_id,
            "leave_application_id": int(leave_application_id),
            "document_type": "medical_certificate",
            "original_filename": Path(filename).name,
            "stored_filename": unique_filename,
            "storage_path": storage_path,
            "mime_type": mime_type,
            "file_size": len(content),
            "checksum_sha256": checksum,
            "status": "active",
            "verification_status": "pending",
        }

        insert_response = (
            supabase.table("documents")
            .insert(metadata)
            .execute()
        )

        if not insert_response.data:
            raise DocumentServiceError(
                "The file was uploaded, but its document record was not saved."
            )

        return insert_response.data[0]

    except DocumentServiceError:
        if storage_uploaded:
            try:
                supabase.storage.from_(BUCKET_NAME).remove([storage_path])
            except Exception:
                pass
        raise
    except Exception as exc:
        if storage_uploaded:
            try:
                supabase.storage.from_(BUCKET_NAME).remove([storage_path])
            except Exception:
                pass
        raise DocumentServiceError(
            f"Unable to upload the medical certificate: {exc}"
        ) from exc


def create_my_document_signed_url(
    supabase: Any,
    user_id: str,
    storage_path: str,
    expires_in: int = 60,
) -> str:
    """Create a short-lived URL for one of the user's own documents."""
    if not user_id or not storage_path:
        raise DocumentServiceError("Document information is incomplete.")

    if not storage_path.startswith(f"{user_id}/"):
        raise DocumentServiceError("You are not authorized to access this file.")

    try:
        response = supabase.storage.from_(BUCKET_NAME).create_signed_url(
            storage_path, expires_in
        )
        if isinstance(response, dict):
            signed_url = response.get("signedURL") or response.get("signedUrl")
        else:
            signed_url = getattr(response, "signed_url", None)

        if not signed_url:
            raise DocumentServiceError("Supabase did not return a signed URL.")
        return signed_url
    except DocumentServiceError:
        raise
    except Exception as exc:
        raise DocumentServiceError(
            f"Unable to create a secure document link: {exc}"
        ) from exc
