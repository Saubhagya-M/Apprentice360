
import streamlit as st
import pandas as pd
from datetime import date

from services.hr_leave_balance_service import (
    HRLeaveBalanceError,
    get_all_leave_balances,
    get_balance_apprentices,
    save_leave_balance,
    initialize_apprentice_leave_balances,
)


def render_hr_leave_balance(supabase, user):

    st.title("HR Leave Balance Management")
    st.caption(
        "Manage annual leave entitlements, carry-forward days "
        "and adjustments for apprentices."
    )

    # Verify logged-in HR user
    if not isinstance(user, dict) or not user.get("id"):
        st.error("Unable to identify the logged-in HR user.")
        return

    # --------------------------------------------------
    # LOAD APPRENTICES
    # --------------------------------------------------

    try:
        apprentices = get_balance_apprentices(supabase)

    except HRLeaveBalanceError as exc:
        st.error(str(exc))
        return

    if not apprentices:
        st.info("No apprentice profiles found.")
        return

    apprentice_options = {
        (
            f"{item.get('apprentice_code', 'N/A')} - "
            f"{item.get('full_name', 'Unknown')}"
        ): item
        for item in apprentices
    }

    st.subheader("Select Apprentice")

    selected_label = st.selectbox(
        "Apprentice",
        options=list(apprentice_options.keys()),
    )

    selected_apprentice = apprentice_options[selected_label]

    profile_id = selected_apprentice["id"]

    st.write(
        f"**Apprenticeship Start Date:** "
        f"{selected_apprentice.get('apprenticeship_start_date') or 'Not available'}"
    )

    st.write(
        f"**Apprenticeship End Date:** "
        f"{selected_apprentice.get('apprenticeship_end_date') or 'Not available'}"
    )

    # --------------------------------------------------
    # LEAVE YEAR
    # --------------------------------------------------

    start_date_value = selected_apprentice.get(
        "apprenticeship_start_date"
    )

    if start_date_value:
        default_year = int(str(start_date_value)[:4])
    else:
        default_year = date.today().year

    st.subheader("Leave Year")

    leave_year = st.number_input(
        "Apprenticeship Leave Year",
        min_value=2000,
        max_value=2100,
        value=default_year,
        step=1,
    )

    st.caption(
        "The leave year is identified by the calendar year "
        "in which the apprenticeship-year period begins."
    )

    # --------------------------------------------------
    # FETCH CURRENT BALANCES
    # --------------------------------------------------

    try:
        all_balances = get_all_leave_balances(
            supabase,
            int(leave_year),
        )

        apprentice_balances = [
            item for item in all_balances
            if item.get("apprentice_profile_id") == profile_id
        ]

    except HRLeaveBalanceError as exc:
        st.error(str(exc))
        return

    balance_map = {
        item["leave_type"]: item
        for item in apprentice_balances
    }

    # --------------------------------------------------
    # CURRENT BALANCE SUMMARY
    # --------------------------------------------------

    st.divider()
    st.subheader("Current Leave Entitlements")

    balance_columns = st.columns(2)

    for index, leave_type in enumerate(["casual", "medical"]):

        balance = balance_map.get(leave_type)

        if balance:
            entitlement = float(balance.get("entitled_days") or 0)
            carry_forward = float(
                balance.get("carry_forward_days") or 0
            )
            adjustment = float(
                balance.get("adjustment_days") or 0
            )
        else:
            entitlement = 0
            carry_forward = 0
            adjustment = 0

        total_available = (
            entitlement + carry_forward + adjustment
        )

        with balance_columns[index]:
            st.metric(
                f"{leave_type.title()} Leave",
                f"{total_available:.1f} days",
            )
            st.caption(
                f"Entitlement: {entitlement:.1f} | "
                f"Carry forward: {carry_forward:.1f} | "
                f"Adjustment: {adjustment:.1f}"
            )

    # --------------------------------------------------
    # INITIALIZE BALANCES
    # --------------------------------------------------

    st.divider()
    st.subheader("Initialize Leave Balances")

    if len(balance_map) < 2:

        st.info(
            "One or both leave balance records are missing."
        )

        if st.button(
            "Initialize Standard Leave Balances",
            type="primary",
        ):

            try:
                with st.spinner("Initializing leave balances..."):

                    initialize_apprentice_leave_balances(
                        supabase=supabase,
                        apprentice_profile_id=profile_id,
                        leave_year=int(leave_year),
                    )

                st.success(
                    "Standard leave balances initialized."
                )
                st.rerun()

            except HRLeaveBalanceError as exc:
                st.error(str(exc))

    else:
        st.success("Both leave balance records are initialized.")

    # --------------------------------------------------
    # EDIT LEAVE BALANCE
    # --------------------------------------------------

    st.divider()
    st.subheader("Update Leave Entitlement")

    st.warning(
        "Changes here overwrite the selected entitlement, "
        "carry-forward and adjustment values. "
        "Do not change these values without authorization."
    )

    selected_leave_type = st.selectbox(
        "Select Leave Type to Update",
        options=["casual", "medical"],
        format_func=lambda x: x.title() + " Leave",
    )

    current_balance = balance_map.get(
        selected_leave_type,
        {},
    )

    default_entitlement = float(
        current_balance.get("entitled_days") or (
            12 if selected_leave_type == "casual" else 20
        )
    )

    default_carry_forward = float(
        current_balance.get("carry_forward_days") or 0
    )

    default_adjustment = float(
        current_balance.get("adjustment_days") or 0
    )

    with st.form("update_leave_balance_form"):

        entitled_days = st.number_input(
            "Annual Entitlement (Days)",
            min_value=0.0,
            max_value=365.0,
            value=default_entitlement,
            step=0.5,
        )

        carry_forward_days = st.number_input(
            "Carry Forward Days",
            min_value=0.0,
            max_value=365.0,
            value=default_carry_forward,
            step=0.5,
        )

        adjustment_days = st.number_input(
            "Adjustment Days",
            min_value=-365.0,
            max_value=365.0,
            value=default_adjustment,
            step=0.5,
        )

        submitted = st.form_submit_button(
            "Save Leave Balance",
            type="primary",
            use_container_width=True,
        )

        if submitted:

            if (
                entitled_days == 0
                and carry_forward_days == 0
                and adjustment_days == 0
            ):
                st.error(
                    "The total leave entitlement cannot be zero."
                )

            else:
                try:
                    with st.spinner("Saving leave balance..."):

                        save_leave_balance(
                            supabase=supabase,
                            apprentice_profile_id=profile_id,
                            leave_type=selected_leave_type,
                            leave_year=int(leave_year),
                            entitled_days=entitled_days,
                            carry_forward_days=carry_forward_days,
                            adjustment_days=adjustment_days,
                        )

                    st.success(
                        f"{selected_leave_type.title()} Leave "
                        "balance updated successfully."
                    )

                    st.rerun()

                except HRLeaveBalanceError as exc:
                    st.error(str(exc))

    # --------------------------------------------------
    # COMPLETE BALANCE TABLE
    # --------------------------------------------------

    st.divider()
    st.subheader("Apprentice Leave Balance Details")

    try:
        refreshed_balances = get_all_leave_balances(
            supabase,
            int(leave_year),
        )

        selected_records = [
            item for item in refreshed_balances
            if item.get("apprentice_profile_id") == profile_id
        ]

        if selected_records:

            balance_df = pd.DataFrame(selected_records)

            display_columns = [
                "leave_type",
                "leave_year",
                "entitled_days",
                "carry_forward_days",
                "adjustment_days",
            ]

            st.dataframe(
                balance_df[display_columns],
                use_container_width=True,
                hide_index=True,
            )

        else:
            st.info("No leave balance records available.")

    except HRLeaveBalanceError as exc:
        st.error(str(exc))
