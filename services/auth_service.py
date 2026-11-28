"""Authentication helpers for Apprentice360.

Apprentices authenticate with their Apprentice ID and password through the
Supabase Edge Function. Supabase Auth remains the source of truth for sessions.
"""

import os
from typing import Any

import requests
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "")
LOGIN_FUNCTION_NAME = "login-with-apprentice-id"
REQUEST_TIMEOUT_SECONDS = 20


class AuthenticationError(Exception):
    """Raised when Apprentice360 authentication cannot be completed."""


def login_with_apprentice_id(
    apprentice_id: str,
    password: str,
) -> dict[str, Any]:
    """Authenticate an apprentice and return the Supabase session payload.

    The Edge Function performs the secure Apprentice ID -> Auth user lookup
    and then validates the password with Supabase Auth.

    Returns a dictionary containing access_token, refresh_token, expires_at,
    and user. Do not print or log the returned tokens.
    """

    if not SUPABASE_URL or not SUPABASE_ANON_KEY:
        raise AuthenticationError(
            "Supabase configuration is missing. Check SUPABASE_URL and "
            "SUPABASE_ANON_KEY in your local environment."
        )

    normalized_id = (apprentice_id or "").strip().upper()
    if not normalized_id or not password:
        raise AuthenticationError("Enter your Apprentice ID and password.")

    endpoint = (
        f"{SUPABASE_URL}/functions/v1/{LOGIN_FUNCTION_NAME}"
    )

    headers = {
        "apikey": SUPABASE_ANON_KEY,
        "Authorization": f"Bearer {SUPABASE_ANON_KEY}",
        "Content-Type": "application/json",
    }

    try:
        response = requests.post(
            endpoint,
            headers=headers,
            json={
                "apprentice_id": normalized_id,
                "password": password,
            },
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException as exc:
        raise AuthenticationError(
            "Unable to contact the authentication service. "
            "Check your internet connection and try again."
        ) from exc

    try:
        payload = response.json()
    except ValueError as exc:
        raise AuthenticationError(
            "The authentication service returned an invalid response."
        ) from exc

    if response.status_code != 200:
        # Do not expose internal server/database details to the user.
        message = payload.get("error", "Invalid Apprentice ID or password.")
        if response.status_code >= 500:
            message = "Login service is temporarily unavailable. Please try again."
        raise AuthenticationError(message)

    required_fields = ("access_token", "refresh_token", "user")
    if not isinstance(payload, dict) or not all(
        payload.get(field) for field in required_fields
    ):
        raise AuthenticationError(
            "Login response is incomplete. Please contact the administrator."
        )

    return payload


def apply_auth_session(supabase_client, session_data: dict[str, Any]) -> None:
    """Attach the returned Supabase Auth session to the supplied client."""

    access_token = session_data.get("access_token")
    refresh_token = session_data.get("refresh_token")

    if not access_token or not refresh_token:
        raise AuthenticationError("The login session is incomplete.")

    try:
        supabase_client.auth.set_session(access_token, refresh_token)
    except Exception as exc:
        raise AuthenticationError(
            "Could not establish your login session. Please sign in again."
        ) from exc


def logout_user(supabase_client) -> None:
    """Sign out the current Supabase Auth session."""

    try:
        supabase_client.auth.sign_out()
    except Exception as exc:
        raise AuthenticationError(
            "Unable to complete logout. Please refresh the application."
        ) from exc
