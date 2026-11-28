from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st

from services.report_export_service import create_hr_excel_report
from services.report_pdf_service import create_hr_pdf_report

from services.report_service import (
    get_apprentice_report_data,
    get_attendance_report_data,
    get_leave_report_data,
    get_document_report_data,
    build_report_summary,
)


def _show_load_error(section: str, error: Exception) -> None:
    st.error(f"Unable to load {section}. Check the relevant Supabase SELECT permissions.")
    st.caption(str(error))


def render_hr_reports(supabase, user):
    st.title("📊 HR Reports & Analytics")
    st.caption("Apprentice, attendance, leave and document reporting.")

    if not user or not user.get("id"):
        st.error("Unable to identify the signed-in user.")
        return

    today = date.today()
    default_start = today - timedelta(days=29)

    with st.expander("Attendance date range", expanded=True):
        col1, col2 = st.columns(2)
        start_date = col1.date_input("From date", value=default_start, key="hr_report_start")
        end_date = col2.date_input("To date", value=today, key="hr_report_end")

    if start_date > end_date:
        st.warning("The start date must be on or before the end date.")
        return

    # Load each dataset independently so a permission issue in one module
    # does not hide the other report sections.
    try:
        apprentice_data = get_apprentice_report_data(supabase)
        profiles = apprentice_data["profiles"]
        departments = apprentice_data["departments"]
    except Exception as error:
        _show_load_error("apprentice and department data", error)
        profiles, departments = [], []

    try:
        attendance = get_attendance_report_data(supabase, start_date, end_date)
    except Exception as error:
        _show_load_error("attendance data", error)
        attendance = []

    try:
        leave_applications = get_leave_report_data(supabase)
    except Exception as error:
        _show_load_error("leave applications", error)
        leave_applications = []

    try:
        documents = get_document_report_data(supabase)
    except Exception as error:
        _show_load_error("document metadata", error)
        documents = []

    summary = build_report_summary(
        profiles, departments, attendance, leave_applications, documents
    )

    st.subheader("Export reports")
    excel_col, pdf_col = st.columns(2)

    try:
        excel_bytes = create_hr_excel_report(
            profiles=profiles,
            attendance=attendance,
            leave_applications=leave_applications,
            documents=documents,
            summary=summary,
        )
        excel_col.download_button(
            label="📥 Download HR Report (Excel)",
            data=excel_bytes,
            file_name=f"Apprentice360_HR_Report_{start_date}_{end_date}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )
    except Exception as error:
        excel_col.error("Unable to prepare the Excel report.")
        excel_col.caption(str(error))

    try:
        logo_path = Path(__file__).resolve().parent.parent / "assets" / "logo.png"
        pdf_bytes = create_hr_pdf_report(
            profiles=profiles,
            attendance=attendance,
            leave_applications=leave_applications,
            documents=documents,
            summary=summary,
            start_date=start_date,
            end_date=end_date,
            logo_path=str(logo_path) if logo_path.is_file() else None,
        )
        pdf_col.download_button(
            label="📄 Download HR Report (PDF)",
            data=pdf_bytes,
            file_name=f"Apprentice360_HR_Report_{start_date}_{end_date}.pdf",
            mime="application/pdf",
            use_container_width=True,
        )
    except Exception as error:
        pdf_col.error("Unable to prepare the PDF report.")
        pdf_col.caption(str(error))

    st.subheader("Overall summary")
    metrics = [
        ("Total apprentices", summary["total_apprentices"]),
        ("Active apprentices", summary["active_apprentices"]),
        ("Departments", summary["total_departments"]),
        ("Attendance rate", f'{summary["attendance_rate"]:.1f}%'),
        ("Leave applications", summary["leave_applications"]),
        ("Documents", summary["documents"]),
    ]
    metric_cols = st.columns(3)
    for index, (label, value) in enumerate(metrics):
        metric_cols[index % 3].metric(label, value)

    st.divider()
    apprentice_tab, attendance_tab, leave_tab, documents_tab = st.tabs(
        ["Apprentices", "Attendance", "Leave", "Documents"]
    )

    with apprentice_tab:
        st.subheader("Apprentice overview")
        c1, c2 = st.columns(2)
        c1.metric("Active profiles", summary["active_apprentices"])
        c2.metric("Other profile statuses", summary["inactive_apprentices"])
        if profiles:
            apprentice_df = pd.DataFrame(profiles)
            display_columns = [
                column for column in [
                    "apprentice_code", "full_name", "department_name",
                    "profile_status", "account_is_active",
                    "apprenticeship_start_date", "apprenticeship_end_date",
                ] if column in apprentice_df.columns
            ]
            st.dataframe(apprentice_df[display_columns], use_container_width=True, hide_index=True)
        else:
            st.info("No apprentice profiles were returned.")

        if profiles:
            department_counts = (
                pd.DataFrame(profiles)["department_name"]
                .fillna("Unassigned").value_counts().rename_axis("Department")
                .reset_index(name="Apprentices")
            )
            st.subheader("Department-wise distribution")
            st.dataframe(department_counts, use_container_width=True, hide_index=True)

    with attendance_tab:
        st.subheader("Attendance summary")
        cols = st.columns(4)
        cols[0].metric("Records", summary["attendance_records"])
        cols[1].metric("Present", summary["present_records"])
        cols[2].metric("Absent", summary["absent_records"])
        cols[3].metric("Half days", summary["half_day_records"])
        st.caption(f"Attendance rate for the selected date range: {summary['attendance_rate']:.1f}%")
        if attendance:
            attendance_df = pd.DataFrame(attendance)
            profile_names = {
                row.get("id"): f'{row.get("full_name", "Unknown")} ({row.get("apprentice_code", "")})'
                for row in profiles
            }
            attendance_df["Apprentice"] = attendance_df["apprentice_profile_id"].map(
                lambda profile_id: profile_names.get(profile_id, f"Profile #{profile_id}")
            )
            cols = [
                column for column in [
                    "attendance_date", "Apprentice", "status", "check_in_at",
                    "check_out_at", "late_minutes", "early_departure_minutes",
                    "working_minutes",
                ] if column in attendance_df.columns
            ]
            st.dataframe(attendance_df[cols], use_container_width=True, hide_index=True)
        else:
            st.info("No attendance records found for the selected date range.")

    with leave_tab:
        st.subheader("Leave applications")
        cols = st.columns(3)
        cols[0].metric("Pending", summary["pending_leaves"])
        cols[1].metric("Approved", summary["approved_leaves"])
        cols[2].metric("Rejected", summary["rejected_leaves"])
        if leave_applications:
            leave_df = pd.DataFrame(leave_applications)
            profile_names = {
                row.get("id"): f'{row.get("full_name", "Unknown")} ({row.get("apprentice_code", "")})'
                for row in profiles
            }
            leave_df["Apprentice"] = leave_df["apprentice_profile_id"].map(
                lambda profile_id: profile_names.get(profile_id, f"Profile #{profile_id}")
            )
            cols = [
                column for column in [
                    "id", "Apprentice", "leave_type", "start_date", "end_date",
                    "total_days", "status", "submitted_at", "reviewed_at",
                ] if column in leave_df.columns
            ]
            st.dataframe(leave_df[cols], use_container_width=True, hide_index=True)
        else:
            st.info("No leave applications were returned.")

    with documents_tab:
        st.subheader("Document verification")
        cols = st.columns(3)
        cols[0].metric("Verified", summary["verified_documents"])
        cols[1].metric("Pending", summary["pending_documents"])
        cols[2].metric("Rejected", summary["rejected_documents"])
        if documents:
            documents_df = pd.DataFrame(documents)
            owner_to_name = {
                row.get("user_id"): f'{row.get("full_name", "Unknown")} ({row.get("apprentice_code", "")})'
                for row in profiles
            }
            documents_df["Apprentice"] = documents_df["owner_user_id"].map(
                lambda owner_id: owner_to_name.get(owner_id, "Unknown apprentice")
            )
            cols = [
                column for column in [
                    "id", "Apprentice", "document_type", "original_filename",
                    "file_size", "mime_type", "status", "verification_status",
                    "uploaded_at", "verified_at",
                ] if column in documents_df.columns
            ]
            st.dataframe(documents_df[cols], use_container_width=True, hide_index=True)
        else:
            st.info("No document records were returned.")

    st.caption("Reports use the currently signed-in HR session and remain subject to Supabase Row Level Security.")
