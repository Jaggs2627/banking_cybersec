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
                "password": "123PrithviRAJ",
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

# Bank SOC Admin Passcode
SOC_ADMIN_PASSCODE = "F13ld_pr0j3ct"

# Read URL parameter (default = Customer Banking App, ?site=bank = Bank SOC)
current_site = st.query_params.get("site", "user").lower()

if current_site == "bank":
    st.set_page_config(page_title="SecurePay | Bank SOC Command Center", page_icon="🛡️", layout="wide")
else:
    st.set_page_config(page_title="SecurePay | Personal Banking", page_icon="📱", layout="centered")

# Helper: Check 7-day lockout status
def check_lock_status(acc):
    if acc["locked_until"] is not None:
        if datetime.now() < acc["locked_until"]:
            return True, acc["locked_until"] - datetime.now()
        else:
            acc["locked_until"] = None
            acc["failed_attempts"] = 0
    return False, None

# Helper: Check if user is actively transacting right now (within last 25 seconds)
def is_user_currently_transacting(acc):
    if acc["last_active_time"] is None:
        return False
    return (datetime.now() - acc["last_active_time"]).total_seconds() <= 25

# Helper: Record audit log
def add_log(user, method, amount, status, details):
    state["logs"].insert(0, {
        "Time": datetime.now().strftime("%H:%M:%S"),
        "Account": user,
        "Auth Method": method,
        "Amount": f"₹{amount:,.2f}",
        "Status": status,
        "Details": details
    })

# ---------------------------------------------------------
# SITE 1: SHARED CUSTOMER BANKING PORTAL (Victim & Hacker)
# ---------------------------------------------------------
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
                        account["last_action_summary"] = f"Paying ₹{amount:,.0f} ({auth_method[:6]})"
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

# ---------------------------------------------------------
# SITE 2: SECURED BANK SOC & MASTER COMMAND CENTER
# ---------------------------------------------------------
def render_bank_soc():
    if "soc_authenticated" not in st.session_state:
        st.session_state.soc_authenticated = False

    if not st.session_state.soc_authenticated:
        st.title("🛡️ SecurePay Bank SOC — Restricted Access")
        st.warning("Authorized Security Operations Center (SOC) Personnel Only. Unauthorized access attempts are blocked.")
        with st.form("soc_login_form"):
            passcode = st.text_input("Enter Bank SOC Admin Passcode", type="password")
            if st.form_submit_button("Authenticate SOC Session"):
                if passcode == SOC_ADMIN_PASSCODE:
                    st.session_state.soc_authenticated = True
                    st.rerun()
                else:
                    add_log("SYSTEM-SOC", "Admin Portal", 0, "INTRUSION BLOCKED", "Invalid SOC Passcode")
                    st.error("🚫 Access Denied: Invalid SOC Admin Passcode.")
        return

    h_col1, h_col2, h_col3 = st.columns([5, 1, 1])
    with h_col1:
        st.title("🛡️ Bank SOC & Master Command Center")
    with h_col2:
        st.write("")
        if st.button("🔄 Refresh Live Feed", use_container_width=True):
            st.rerun()
    with h_col3:
        st.write("")
        if st.button("♻️ Reset Demo", use_container_width=True):
            for acc in state["accounts"].values():
                acc["failed_attempts"] = 0
                acc["locked_until"] = None
                acc["last_active_time"] = None
                acc["last_action_summary"] = "Idle"
            state["pending_approvals"].clear()
            state["logs"].clear()
            st.rerun()

    st.divider()

    bank_area, user_terminals_area = st.columns([3, 1], gap="large")

    with bank_area:
        pending_list = [tx for tx in state["pending_approvals"] if tx["status"] == "Pending"]
        locked_count = sum(1 for acc in state["accounts"].values() if check_lock_status(acc)[0])

        m1, m2, m3 = st.columns(3)
        m1.metric("Pending Permissions", len(pending_list))
        m2.metric("Locked Accounts (7d)", locked_count)
        m3.metric("Total Audited Events", len(state["logs"]))

        st.subheader("🚦 Live Transaction Permission Queue")
        if not pending_list:
            st.info("No transactions currently waiting for bank authorization.")
        else:
            for tx in pending_list:
                with st.container(border=True):
                    c1, c2, c3 = st.columns([3, 1, 1])
                    with c1:
                        st.markdown(
                            f"**{tx['tx_id']}** | Account: **{tx['user']}**  \n"
                            f"Amount: **₹{tx['amount']:,.2f}** $\\rightarrow$ Recipient: `{tx['recipient']}`  \n"
                            f"Method: `{tx['method']}` | Time: `{tx['time']}`"
                        )
                    with c2:
                        if st.button("✅ Allow", key=f"allow_{tx['tx_id']}", use_container_width=True):
                            acc = state["accounts"][tx["user"]]
                            if acc["balance"] >= tx["amount"]:
                                acc["balance"] -= tx["amount"]
                                tx["status"] = "Approved"
                                acc["last_action_summary"] = f"Approved ₹{tx['amount']:,.0f}"
                                add_log(tx["user"], tx["method"], tx["amount"], "APPROVED & SETTLED", f"To {tx['recipient']}")
                                st.rerun()
                    with c3:
                        if st.button("🚫 Block (7d Lock)", key=f"block_{tx['tx_id']}", use_container_width=True):
                            acc = state["accounts"][tx["user"]]
                            tx["status"] = "Blocked"
                            acc["locked_until"] = datetime.now() + timedelta(days=7)
                            acc["last_action_summary"] = "Blocked by Bank (7d)"
                            add_log(tx["user"], tx["method"], tx["amount"], "BLOCKED & LOCKED (7D)", "Flagged malicious by SOC")
                            st.rerun()

        st.subheader("🔒 7-Day Account Lockout & Security Status")
        for uname, acc in state["accounts"].items():
            is_locked, rem = check_lock_status(acc)
            if is_locked:
                days = rem.days
                hours, r = divmod(rem.seconds, 3600)
                mins, _ = divmod(r, 60)
                lcol1, lcol2 = st.columns([4, 1])
                lcol1.error(f"**{uname}** — LOCKED ({days}d {hours}h {mins}m remaining) | Failed Attempts: {acc['failed_attempts']}/5")
                if lcol2.button("Unlock", key=f"unlock_{uname}", use_container_width=True):
                    acc["locked_until"] = None
                    acc["failed_attempts"] = 0
                    acc["last_action_summary"] = f"Approved ₹{tx['amount']:,.0f}"
                    add_log(tx["user"], tx["method"], tx["amount"], "APPROVED & SETTLED", f"To {tx['recipient']}")
