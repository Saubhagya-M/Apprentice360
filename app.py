import os
import base64
from pathlib import Path
from pages.hr_user_management import render_hr_user_management
from pages.hr_apprentices import render_hr_apprentices
from pages.hr_apprentice_profile import render_hr_apprentice_profile
from pages.hr_reports import render_hr_reports
from pages.hr_notices import render_hr_notices
from pages.attendance import render_attendance
from pages.my_documents import render_my_documents
from pages.leave import render_leave
from pages.hr_attendance import render_hr_attendance
from pages.profile import render_profile
import streamlit as st
from pages.hr_departments import render_hr_departments
from pages.dashboard import render_dashboard
from dotenv import load_dotenv
from pages.hr_leave_balance import render_hr_leave_balance
from pages.hr_leave import render_hr_leave
from supabase import create_client
from services.notification_service import get_unread_count
from pages.notices import render_notices
#from pages.my_notifications import render_my_notifications
from pages.hr_documents import render_hr_documents
from pages.my_notifications import render_my_notifications
from pages.attendance import render_attendance
import requests
from services.auth_service import (
    AuthenticationError,
    apply_auth_session,
    login_with_apprentice_id,
)

# =========================================================
# 1. CONFIGURATION
# =========================================================

load_dotenv()

st.set_page_config(
    page_title="Apprentice360",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)



# def apply_app_watermark():
    

def apply_app_watermark():
    logo_path = Path(__file__).resolve().parent / "assets" / "logo.png"

    if not logo_path.is_file():
        st.warning(f"Watermark image not found: {logo_path}")
        return

    encoded_logo = base64.b64encode(
        logo_path.read_bytes()
    ).decode("utf-8")

    watermark_css = f"""
    <style>
    /* Main application background */
    .stApp {{
        position: relative;
        background: transparent !important;
    }}

    /* Fixed watermark across the entire application */
    .stApp::before {{
        content: "";
        position: fixed;
        inset: 0;
        background-image: url("data:image/png;base64,{encoded_logo}");
        background-repeat: no-repeat;
        background-position: center center;
        background-size: min(85vw, 1100px) auto;
        opacity: 0.3;
        pointer-events: none;
        z-index: 0;
    }}

    /* Keep application content above the watermark */
    [data-testid="stAppViewContainer"] {{
        position: relative;
        z-index: 1;
        background: transparent !important;
    }}

    [data-testid="stMain"],
    [data-testid="stMainBlockContainer"],
    [data-testid="stHeader"],
    [data-testid="stSidebar"],
    [data-testid="stSidebar"] > div:first-child {{
        background: transparent !important;
    }}

    /* Keep text, forms and buttons readable */
    .main .block-container {{
        position: relative;
        z-index: 1;
    }}
    </style>
    """

    st.markdown(watermark_css, unsafe_allow_html=True)


apply_app_watermark()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY")

if not SUPABASE_URL or not SUPABASE_ANON_KEY:
    st.error("Supabase configuration is missing. Check your .env file.")
    st.stop()

# Set APP_URL to your deployed Streamlit URL when publishing.
APP_URL = os.getenv("APP_URL", "http://localhost:8502")

# =========================================================
# 2. SESSION INITIALIZATION
# =========================================================

DEFAULTS = {
    "logged_in": False,
    "user": None,
    "role": None,
    "access_token": None,
    "refresh_token": None,
    "recovery_verified": False,
    "show_forgot_password": False,
    "supabase_client": None,
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value

if st.session_state.supabase_client is None:
    st.session_state.supabase_client = create_client(
        SUPABASE_URL,
        SUPABASE_ANON_KEY,
    )

supabase = st.session_state.supabase_client

# =========================================================
# 3. VERIFY PASSWORD-RECOVERY LINK
# =========================================================

# Supabase may return either a PKCE code or a token_hash,
# depending on the email template and Auth configuration.
auth_code = st.query_params.get("code")
token_hash = st.query_params.get("token_hash")
recovery_type = st.query_params.get("type")

if not st.session_state.recovery_verified:
    if auth_code:
        try:
            recovery_result = supabase.auth.exchange_code_for_session(auth_code)

            if recovery_result.session:
                st.session_state.recovery_verified = True
                st.query_params.clear()
                st.rerun()
            else:
                st.error("Unable to verify your password-recovery link.")

        except Exception:
            st.error(
                "Password-recovery verification failed. "
                "The link may be invalid or expired. Request a new email."
            )

    elif token_hash and recovery_type == "recovery":
        try:
            recovery_result = supabase.auth.verify_otp(
                {
                    "token_hash": token_hash,
                    "type": "recovery",
                }
            )

            if recovery_result.session:
                st.session_state.recovery_verified = True
                st.query_params.clear()
                st.rerun()
            else:
                st.error("Unable to verify your password-recovery link.")

        except Exception:
            st.error(
                "Your recovery link is invalid or expired. "
                "Please request a new password-recovery email."
            )

# =========================================================
# 4. PASSWORD-RESET PAGE
# =========================================================

def password_reset_page():
    st.title("🔐 Reset Your Password")
    st.write("Create a new password for your Apprentice360 account.")

    with st.form("password_reset_form"):
        new_password = st.text_input(
            "New Password",
            type="password",
        )
        confirm_password = st.text_input(
            "Confirm New Password",
            type="password",
        )
        submitted = st.form_submit_button(
            "Update Password",
            use_container_width=True,
        )

    if submitted:
        if not new_password or not confirm_password:
            st.error("Please fill in both password fields.")
        elif len(new_password) < 8:
            st.error("Password must contain at least 8 characters.")
        elif new_password != confirm_password:
            st.error("Passwords do not match.")
        else:
            try:
                supabase.auth.update_user({"password": new_password})

                st.session_state.recovery_verified = False
                st.session_state.logged_in = False
                st.session_state.user = None
                st.session_state.role = None
                st.session_state.access_token = None
                st.session_state.refresh_token = None

                try:
                    supabase.auth.sign_out()
                except Exception:
                    pass

                st.success("Password updated successfully!")
                st.info(
                    "You can now log in using your Apprentice ID "
                    "and your new password."
                )

                if st.button("Return to Login"):
                    st.rerun()

            except Exception:
                st.error(
                    "Unable to update your password. "
                    "Your recovery link may have expired."
                )

# =========================================================
# 5. FORGOT-PASSWORD PAGE
# =========================================================

def forgot_password_page():
    st.title("Forgot Password?")
    st.write(
        "Enter the registered email address associated "
        "with your Apprentice360 account."
    )

    with st.form("forgot_password_form"):
        email = st.text_input("Registered Email Address")
        submitted = st.form_submit_button(
            "Send Recovery Email",
            use_container_width=True,
        )

    if submitted:
        if not email or "@" not in email:
            st.error("Enter a valid email address.")
        else:
            try:
                supabase.auth.reset_password_for_email(
                    email.strip(),
                    options={"redirect_to": APP_URL},
                )

                # Use a generic response to avoid revealing whether
                # an email address belongs to an account.
                st.success(
                    "If this email belongs to an account, "
                    "a recovery email has been requested."
                )
                st.info(
                    "Open the recovery email and click the "
                    "'Reset your password' link."
                )

                except Exception as exc:
                    print("PASSWORD RECOVERY ERROR:", repr(exc))
                    st.error("Unable to request password recovery.")

    if st.button("Back to Login"):
        st.session_state.show_forgot_password = False
        st.rerun()

# =========================================================
# 6. LOGIN PAGE
# =========================================================

def login_page():
    st.title("🎓 Apprentice360")
    st.subheader("Apprenticeship Management Portal")
    st.write("Sign in using your Apprentice ID and password.")

    with st.form("login_form"):
        apprentice_id = st.text_input(
            "Apprentice ID",
            placeholder="Enter your Apprentice ID",
        )
        password = st.text_input(
            "Password",
            type="password",
            placeholder="Enter your password",
        )
        submitted = st.form_submit_button(
            "Login",
            use_container_width=True,
        )

    if submitted:
        if not apprentice_id.strip() or not password:
            st.error("Enter both Apprentice ID and password.")
        else:
            try:
                # The service calls the deployed Supabase Edge Function.
                login_data = login_with_apprentice_id(
                    apprentice_id,
                    password,
                )

                # Attach the returned Supabase Auth session to the
                # same client used for RLS-protected database queries.
                apply_auth_session(supabase, login_data)

                user_data = login_data.get("user", {})
                user_id = user_data.get("id")

                if not user_id:
                    supabase.auth.sign_out()
                    st.error("Login response did not contain a user ID.")
                    return

                # Read the application profile using the authenticated
                # user's session. RLS must allow the user to read their
                # own row in public.users.
                profile_result = (
                    supabase.table("users")
                    .select(
                        "username, role, is_active, must_change_password"
                    )
                    .eq("id", user_id)
                    .maybe_single()
                    .execute()
                )

                profile = profile_result.data

                if not profile or not profile.get("is_active"):
                    supabase.auth.sign_out()
                    st.error(
                        "Your application account is inactive or "
                        "has not been configured. Contact HR."
                    )
                    return

                st.session_state.logged_in = True
                st.session_state.user = {
                    "id": user_id,
                    "email": user_data.get("email"),
                    "username": profile.get("username") or apprentice_id.strip().upper(),
                }
                st.session_state.role = profile.get("role")
                st.session_state.access_token = login_data.get("access_token")
                st.session_state.refresh_token = login_data.get("refresh_token")
                # TEMPORARY: Test HR-only registration authorization
                if st.button("Test Registration Security"):
                    try:
                        response = requests.post(
                            f"{SUPABASE_URL}/functions/v1/register-apprentice",
                            headers={
                                "apikey": SUPABASE_ANON_KEY,
                                "Authorization": f"Bearer {st.session_state.access_token}",
                                "Content-Type": "application/json",
                            },
                            json={},
                            timeout=20,
                        )

                        st.write("HTTP Status:", response.status_code)
                        st.write("Response:", response.json())

                    except Exception:
                        st.error("Security test request failed.")
                st.success("Login successful!")
                st.rerun()

            except AuthenticationError as error:
                st.error(str(error))
            except Exception:
                st.error(
                    "An unexpected login error occurred. "
                    "Please try again or contact the administrator."
                )

    st.divider()

    if st.button("Forgot Password?"):
        st.session_state.show_forgot_password = True
        st.rerun()

# =========================================================
# 7. DASHBOARD
# =========================================================

def dashboard_page():
    user = st.session_state.user
    role = st.session_state.role

    if not user or not role:
        st.session_state.logged_in = False
        st.rerun()
    st.sidebar.title("🎓 Apprentice360")
    st.sidebar.write(f"Welcome, {user.get('username', 'User')}")
    st.sidebar.caption(f"Role: {role.replace('_', ' ').title()}")
    st.sidebar.divider()

    if role == "apprentice":
        menu = [
            "Dashboard",
            "My Attendance",
            "Leave Applications",
            "My Documents",
            "Notices",
            "My Profile",
            "My Notifications",
        ]
    elif role == "hr_admin":
        menu = [
            "Dashboard",
            "Apprentice Management",
            "Apprentice Profiles",
            "Attendance Management",
            "HR Attendance",
            "Leave Management",
            "Departments",
            "Notices",
            "Reports",
            "User Management",
            "Leave Balance Management",
            "Document Verification",
            "Notice Management",
            "My Notifications",
        ]
    elif role == "management":
        menu = [
            "Dashboard",
            "Attendance Reports",
            "Leave Reports",
            "Department Overview",
            "Notices",
            "My Notifications",
        ]
    else:
        st.error("Your account has an unrecognized role.")
        return

        # Get unread notification count for the logged-in user
    try:
        unread_count = get_unread_count(
            supabase,
            user.get("id")
        )
    except Exception:
        unread_count = 0


    # Display unread count beside My Notifications
    def format_menu_label(page):
        if page == "My Notifications" and unread_count > 0:
            return f"My Notifications ({unread_count})"

        return page


    selected_page = st.sidebar.radio(
        "Navigation",
        menu,
        format_func=format_menu_label
    )
        

    if st.sidebar.button("Logout"):
        try:
            supabase.auth.sign_out()
        except Exception:
            pass

        for key in [
            "logged_in",
            "user",
            "role",
            "access_token",
            "refresh_token",
        ]:
            st.session_state[key] = DEFAULTS[key]

        st.rerun()

    st.title(f"Welcome to {selected_page}")
    st.write(f"Hello, **{user.get('username', 'User')}**.")
    if selected_page == "My Profile":
        render_profile(supabase, user)

    elif selected_page == "My Attendance":
        render_attendance(supabase, user)

    elif selected_page == "Leave Applications":
        if role == "apprentice":
            render_leave(supabase, user)
        else:
            st.error("You are not authorized to access this page.")
    elif selected_page == "My Documents":
        if role == "apprentice":
            render_my_documents(supabase, user)
        else:
            st.error("You are not authorized to access this page.")
    elif selected_page == "Leave Balance Management":
        if role == "hr_admin":
            render_hr_leave_balance(supabase, user)
        else:
            st.error("You are not authorized to access this page.")

    # elif selected_page == "Leave Management":
    #     if role == "hr_admin":
    #         render_hr_leave(supabase, user)
    #     else:
    #         st.error("You are not authorized to access this page.")
    elif selected_page == "HR Attendance":
        if role == "hr_admin":
            render_hr_attendance(supabase, user)
        else:
            st.error("You are not authorized to access this page.")
    elif selected_page == "Leave Management":
        if role == "hr_admin":
            render_hr_leave(supabase, user)
        else:
            st.error("You are not authorized to access this page.")
    elif selected_page == "Document Verification":
        if role == "hr_admin":
            render_hr_documents(supabase, user)
        else:
            st.error("You are not authorized to access this page.")
    elif selected_page == "Notice Management":
        if role == "hr_admin":
            render_hr_notices(supabase, user)
        else:
            st.error("You are not authorized to access this page.")
    elif selected_page == "Departments":
        if role == "hr_admin":
            render_hr_departments(supabase, user)
        else:
            st.error("You are not authorized to access this page.")
    elif selected_page == "Reports":
        if role == "hr_admin":
            render_hr_reports(supabase, user)
        else:
            st.error("You are not authorized to access this page.")
    elif selected_page == "User Management":
        if role == "hr_admin":
            render_hr_user_management(supabase, user)
        else:
            st.error("You are not authorized to access this page.")
    elif selected_page == "Apprentice Profiles":
        if role == "hr_admin":
            render_hr_apprentice_profile(supabase, user)
        else:
            st.error("You are not authorized to access this page.")
    elif selected_page == "Apprentice Management":
        if role == "hr_admin":
            render_hr_apprentices(supabase, user)
        else:
            st.error("You are not authorized to access this page.")
    elif selected_page == "Notices":
        if role in ("apprentice", "hr_admin", "management"):
            render_notices(supabase, user)
        else:
            st.error("You are not authorized to access this page.")
    elif selected_page == "My Notifications":
        if role in ("apprentice", "hr_admin", "management"):
            render_my_notifications(supabase, user)
        else:
            st.error("You are not authorized to access this page.")
    elif selected_page == "Dashboard":
        if role == "apprentice":
            render_dashboard(supabase, user)

        elif role == "hr_admin":
            st.subheader("HR Administration Dashboard")
            st.info("Welcome to the Apprentice360 HR Portal.")

        elif role == "management":
            st.subheader("Management Dashboard")
            st.info("Welcome to the Apprentice360 Management Portal.")

    else:
        st.info(
        f"The {selected_page} module will be implemented "
        "and connected to Supabase next."
        )

# =========================================================
# 8. MAIN APPLICATION ROUTER
# =========================================================

if st.session_state.recovery_verified:
    password_reset_page()
elif st.session_state.logged_in:
    dashboard_page()
elif st.session_state.show_forgot_password:
    forgot_password_page()
else:
    login_page()
