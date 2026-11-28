import streamlit as st
from datetime import datetime, timedelta

# ---------------------------------------------------------
# SHARED GLOBAL STATE (Connects both sites in real time)
# ---------------------------------------------------------
@st.cache_resource
def get_shared_bank_state():
    return {
        "accounts": {
            "Siddhant Shithole (ACC-101)": {
                "balance": 50000.0,
                "pin": "1234",
                "cvv": "842",
                "password": "Siddhant123",
                "failed_attempts": 0,
                "locked_until": None,
                "last_active_time": None,
                "last_action_summary": "Idle"
            },
            "Prithviraj Chavan (ACC-102)": {
                "balance": 75000.0,
                "pin": "4321",
                "cvv": "319",
                "password": "123Prithviraj",
                "failed_attempts": 0,
                "locked_until": None,
                "last_active_time": None,
                "last_action_summary": "Idle"
            },
            "Jagriti Gattani (ACC-103)": {
                "balance": 32000.0,
                "pin": "9876",
                "cvv": "507",
                "password": "J@griti_24",
                "failed_attempts": 0,
                "locked_until": None,
                "last_active_time": None,
                "last_action_summary": "Idle"
            }
        },
        "pending_approvals": [],
        "logs": []
    }

state = get_shared_bank_state()

SOC_ADMIN_PASSCODE = "F13ld_pr0ject"
current_site = st.query_params.get("site", "user").lower()

if current_site == "bank":
    st.set_page_config(page_title="SecurePay | Bank SOC Command Center", page_icon="🛡️", layout="wide")
else:
    st.set_page_config(page_title="SecurePay | Personal Banking", page_icon="📱", layout="centered")

def check_lock_status(acc):
    if acc["locked_until"] is not None:
        if datetime.now() < acc["locked_until"]:
            return True, acc["locked_until"] - datetime.now()
        else:
            acc["locked_until"] = None
            acc["failed_attempts"] = 0
    return False, None

def is_user_currently_transacting(acc):
    if acc["last_active_time"] is None:
        return False
    return (datetime.now() - acc["last_active_time"]).total_seconds() <= 25

def add_log(user, method, amount, status, details):
    state["logs"].insert(0, {
        "Time": datetime.now().strftime("%H:%M:%S"),
        "Account": user,
        "Auth Method": method,
        "Amount": f"₹{amount:,.2f}",
        "Status": status,
        "Details": details
    })

def render_user_portal():
    top_col1, top_col2 = st.columns([4, 1])
    with top_col1:
        st.title("📱 SecurePay Personal Banking")
    with top_col2:
        st.write("")
        if st.button("🔄 Refresh", use_container_width=True):
            st.rerun()

    selected_user = st.selectbox("Select Account", list(state["accounts"].keys()))
    account = state["accounts"][selected_user]

    st.divider()
    col1, col2 = st.columns(2)
    col1.metric("Available Balance", f"₹{account['balance']:,.2f}")
    col2.metric("Failed Security Attempts", f"{account['failed_attempts']} / 5")

    is_locked, remaining_time = check_lock_status(account)

    if is_locked:
        days = remaining_time.days
        hours, rem = divmod(remaining_time.seconds, 3600)
        minutes, _ = divmod(rem, 60)
        st.error(
            f"🚨 **ACCOUNT LOCKED FOR 7 DAYS** due to 5 failed security attempts or SOC security block.\n\n"
            f"Time remaining: **{days} days, {hours} hours, {minutes} minutes**."
        )
    else:
        st.subheader("💸 Make a Payment")
        recipient = st.text_input("Recipient UPI / Account ID", value="merchant.store@upi")
        amount = st.number_input("Amount (₹)", min_value=100.0, max_value=100000.0, value=2500.0, step=500.0)

        auth_method = st.radio(
            "Choose Multi-Factor Authentication (MFA) Method:",
            [
                "1. PIN + Biometric Verification",
                "2. PIN + Debit Card Security Code (CVV)",
                "3. PIN + Account Password"
            ]
        )

        with st.form("payment_form"):
            entered_pin = st.text_input("Enter 4-Digit ATM/UPI PIN", type="password", max_chars=4)

            biometric_verified = False
            entered_cvv = ""
            entered_password = ""

            if auth_method.startswith("1."):
                biometric_verified = st.checkbox("👆 Tap to Scan Fingerprint / Face ID (Simulated Biometric)")
            elif auth_method.startswith("2."):
                entered_cvv = st.text_input("Enter 3-Digit Security Number (Back of Debit Card)", type="password", max_chars=3)
            elif auth_method.startswith("3."):
                entered_password = st.text_input("Enter Banking Password", type="password")

            submit_payment = st.form_submit_button("Authorize & Send Money", use_container_width=True)

            if submit_payment:
                account["last_active_time"] = datetime.now()

                if amount > account["balance"]:
                    st.warning("Insufficient balance for this transaction.")
                else:
                    auth_passed = False
                    if auth_method.startswith("1."):
                        auth_passed = (entered_pin == account["pin"]) and biometric_verified
                    elif auth_method.startswith("2."):
                        auth_passed = (entered_pin == account["pin"]) and (entered_cvv == account["cvv"])
                    elif auth_method.startswith("3."):
                        auth_passed = (entered_pin == account["pin"]) and (entered_password == account["password"])

                    if auth_passed:
                        account["failed_attempts"] = 0
                        tx_id = f"TXN-{1000 + len(state['logs']) + 1}"
                        account["last_action_summary"] = f"Paying ₹{amount:,.0f}"
                        state["pending_approvals"].append({
                            "tx_id": tx_id,
                            "user": selected_user,
                            "recipient": recipient,
                            "amount": amount,
                            "method": auth_method,
                            "time": datetime.now().strftime("%H:%M:%S"),
                            "status": "Pending"
                        })
                        add_log(selected_user, auth_method, amount, "PENDING SOC PERMISSION", f"To {recipient}")
                        st.success(f"✅ Authentication Passed! Request **{tx_id}** sent to Bank SOC for final permission.")
                    else:
                        account["failed_attempts"] += 1
                        remaining_tries = 5 - account["failed_attempts"]
                        account["last_action_summary"] = f"Failed Auth ({account['failed_attempts']}/5)"
                        if account["failed_attempts"] >= 5:
                            account["locked_until"] = datetime.now() + timedelta(days=7)
                            add_log(selected_user, auth_method, amount, "LOCKED (7 DAYS)", "5 consecutive failed attempts")
                            st.error("🚨 5 incorrect attempts reached! Account has been locked for 7 days.")
                            st.rerun()
                        else:
                            add_log(selected_user, auth_method, amount, "FAILED AUTH", f"{remaining_tries} attempts left")
                            st.error(f"❌ Authentication Failed! Only **{remaining_tries}** attempts remaining before a 7-day lockout.")

def render_bank_soc():
    if "soc_authenticated" not in st.session_state:
        st.session_state.soc_authenticated = False

    if not st.session_state.soc_authenticated:
        st.title("🛡️ SecurePay Bank SOC — Restricted Access")
        st.warning("
