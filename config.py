"""
Apprentice360 - Central Configuration File
Application: Smart Apprentice Management System
Technology: Python + Streamlit + MySQL
"""
import os
from pathlib import Path
from datetime import time, date
from zoneinfo import ZoneInfo

from dotenv import load_dotenv 


# ============================================================
# 1. ENVIRONMENT VARIABLE LOADING
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")


# ============================================================
# 2. APPLICATION INFORMATION
# ============================================================

APP_NAME = "Apprentice360"
APP_VERSION = "1.0.0"

APP_DESCRIPTION = (
    "Smart Apprentice Attendance and Management System"
)

APP_ENV = os.getenv("APP_ENV", "development")

DEBUG = APP_ENV == "development"

TIMEZONE_NAME = "Asia/Kolkata"
TIMEZONE = ZoneInfo(TIMEZONE_NAME)


# ============================================================
# 3. PROJECT DIRECTORY PATHS
# ============================================================

ASSETS_DIR = BASE_DIR / "assets"
PAGES_DIR = BASE_DIR / "pages"
DATABASE_DIR = BASE_DIR / "database"
SERVICES_DIR = BASE_DIR / "services"
UTILS_DIR = BASE_DIR / "utils"

UPLOAD_DIR = BASE_DIR / "uploads"
REPORT_DIR = BASE_DIR / "reports"

LOGO_PATH = ASSETS_DIR / "logo.png"
CSS_PATH = ASSETS_DIR / "styles.css"

# Ensure required storage directories exist.
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# 4. DATABASE CONFIGURATION
# ============================================================

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "3306"))

DB_NAME = os.getenv("DB_NAME", "apprentice360")

DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD")

DB_CHARSET = "utf8mb4"

DB_CONNECTION_TIMEOUT = 10

DB_AUTOCOMMIT = False


# ============================================================
# 5. SECURITY CONFIGURATION
# ============================================================

SECRET_KEY = os.getenv("SECRET_KEY")

PASSWORD_HASH_ALGORITHM = "argon2"

MIN_PASSWORD_LENGTH = 8

MAX_LOGIN_ATTEMPTS = 5

SESSION_TIMEOUT_MINUTES = 30

REQUIRE_SECURE_COOKIE = APP_ENV == "production"


# ============================================================
# 6. USER ROLES
# ============================================================

ROLE_APPRENTICE = "apprentice"

ROLE_HR_ADMIN = "hr_admin"

ROLE_MANAGEMENT = "management"

USER_ROLES = [
    ROLE_APPRENTICE,
    ROLE_HR_ADMIN,
    ROLE_MANAGEMENT
]


# ============================================================
# 7. ATTENDANCE CONFIGURATION
# ============================================================

OFFICE_START_TIME = time(9, 30)

OFFICE_END_TIME = time(17, 30)

GRACE_PERIOD_MINUTES = 15

STANDARD_WORKING_HOURS = 8

HALF_DAY_HOURS = 4

ATTENDANCE_TIMEZONE = TIMEZONE

MAX_DAILY_CHECKINS = 1

ALLOW_EARLY_CHECKOUT = False

ALLOW_MANUAL_ATTENDANCE = False

ATTENDANCE_STATUS = [
    "Present",
    "Absent",
    "Late",
    "Half Day",
    "Holiday",
    "Weekly Off",
    "Leave"
]


# ============================================================
# 8. LEAVE MANAGEMENT CONFIGURATION
# ============================================================

LEAVE_TYPES = [
    "Casual Leave",
    "Medical Leave"
]

# These are initial configurable values.
# Replace them with officially approved HR policies.

CL_ANNUAL_LIMIT = 0

ML_ANNUAL_LIMIT = 0

MAX_LEAVE_DAYS = 30

LEAVE_YEAR_START_MONTH = 1

LEAVE_YEAR_START_DAY = 1

LEAVE_APPROVAL_REQUIRED = True

LEAVE_ATTACHMENT_REQUIRED = False

ALLOW_LEAVE_CANCELLATION = True

LEAVE_STATUS = [
    "Pending",
    "Approved",
    "Rejected",
    "Cancelled"
]


# ============================================================
# 9. FILE UPLOAD CONFIGURATION
# ============================================================

MAX_UPLOAD_SIZE_MB = 5

MAX_UPLOAD_SIZE_BYTES = (
    MAX_UPLOAD_SIZE_MB * 1024 * 1024
)

ALLOWED_EXTENSIONS = [
    ".pdf",
    ".jpg",
    ".jpeg",
    ".png"
]

MAX_FILE_COUNT = 5

UPLOAD_FOLDER = UPLOAD_DIR


# ============================================================
# 10. REPORT CONFIGURATION
# ============================================================

DEFAULT_REPORT_FORMAT = "PDF"

REPORT_FORMATS = [
    "PDF",
    "Excel"
]

PDF_PAGE_SIZE = "A4"

DATE_FORMAT = "%d-%m-%Y"

DATETIME_FORMAT = "%d-%m-%Y %I:%M %p"

REPORT_FILENAME_PREFIX = "Apprentice360_Report"

REPORT_STORAGE_PATH = REPORT_DIR


# ============================================================
# 11. NOTIFICATION CONFIGURATION
# ============================================================

ENABLE_NOTIFICATIONS = True

ENABLE_EMAIL_NOTIFICATIONS = False

ENABLE_IN_APP_NOTIFICATIONS = True

NOTIFICATION_TYPES = [
    "Leave Application",
    "Leave Approved",
    "Leave Rejected",
    "Attendance Alert",
    "HR Announcement"
]


# ============================================================
# 12. PAGINATION AND DISPLAY CONFIGURATION
# ============================================================

DEFAULT_PAGE_SIZE = 10

MAX_PAGE_SIZE = 100

DEFAULT_DASHBOARD_PERIOD = 30

DEFAULT_CHART_HEIGHT = 350

SHOW_SIDEBAR = True


# ============================================================
# 13. APPLICATION VALIDATION
# ============================================================

def validate_configuration():

    if APP_ENV not in ["development", "production"]:
        raise ValueError("Invalid APP_ENV configuration.")

    if not DB_PASSWORD:
        raise ValueError("DB_PASSWORD is not configured.")

    if not SECRET_KEY:
        raise ValueError("SECRET_KEY is not configured.")

    if DB_PORT < 1 or DB_PORT > 65535:
        raise ValueError("Invalid database port.")

    if MIN_PASSWORD_LENGTH < 8:
        raise ValueError("Password length must be at least 8.")

    if MAX_UPLOAD_SIZE_MB <= 0:
        raise ValueError("Invalid upload size.")

    if SESSION_TIMEOUT_MINUTES <= 0:
        raise ValueError("Invalid session timeout.")