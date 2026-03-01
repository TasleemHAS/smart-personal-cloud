import streamlit as st
import os
import pandas as pd
import sqlite3
import matplotlib.pyplot as plt
from collections import Counter
import shutil

from database import (
    init_db,
    register_user,
    login_user,
    create_alert,
    get_alerts,
    is_admin_user,
    add_file_record,
    delete_file_record,
    log_login_attempt,
    get_failed_attempts,
    get_storage_limit,
    get_total_user_storage
)

from storage_manager import save_file, delete_file
from monitor import get_large_files, detect_duplicates
from backup_engine import backup_file


# ================= INITIALIZE =================
init_db()
st.set_page_config(page_title="Smart Cloud AWS Console", layout="wide")

STORAGE_PATH = "storage"
BACKUP_PATH = "backups"

# ================= AWS + CYBER UI =================
st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #0f172a, #111827);
    color: #e5e7eb;
}
section[data-testid="stSidebar"] {
    background: #0b1220;
}
div.stButton > button {
    background: linear-gradient(90deg, #1d4ed8, #2563eb);
    color: white;
    border-radius: 8px;
    font-weight: 600;
}
.aws-card {
    background: rgba(255,255,255,0.04);
    padding: 20px;
    border-radius: 12px;
    margin-bottom: 20px;
    border: 1px solid rgba(59,130,246,0.2);
}
[data-testid="stMetric"] {
    background: rgba(255,255,255,0.03);
    padding: 15px;
    border-radius: 10px;
}
</style>
""", unsafe_allow_html=True)

# ================= SESSION =================
if "user" not in st.session_state:
    st.session_state.user = None


# ================= AUTH =================
def login():
    st.title("🔵 Smart Personal Cloud - AWS Security Console")

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Login"):
        if login_user(username, password):
            log_login_attempt(username, 1)
            # ❌ REMOVED reset_login_attempts(username)
            st.session_state.user = username
            st.success("Access Granted")
            st.rerun()
        else:
            log_login_attempt(username, 0)
            if get_failed_attempts(username) >= 3:
                create_alert(username, "🔐 Multiple failed login attempts detected")
            st.error("Access Denied")


def register():
    st.title("Create AWS Cloud Account")

    username = st.text_input("New Username")
    password = st.text_input("New Password", type="password")

    if st.button("Register"):
        if register_user(username, password):
            st.success("Account Created Successfully")
        else:
            st.error("Username already exists")


# ================= DASHBOARD =================
def dashboard():

    is_admin = is_admin_user(st.session_state.user)

    menu_options = [
        "📁 Cloud",
        "📊 Analytics",
        "📂 Large Files",
        "🧬 Duplicates",
        "🔄 Backup",
        "🚨 Alerts"
    ]

    if is_admin:
        menu_options.append("👨‍💼 Admin Panel")

    menu_options.append("Logout")

    menu = st.sidebar.radio("Navigation", menu_options)

    user_folder = os.path.join(STORAGE_PATH, st.session_state.user)
    backup_folder = os.path.join(BACKUP_PATH, st.session_state.user)
    os.makedirs(user_folder, exist_ok=True)
    os.makedirs(backup_folder, exist_ok=True)

    st.markdown(f"""
    <div class="aws-card">
        <h2>Welcome {st.session_state.user}</h2>
        <p>System Status: <span style="color:#38bdf8;">SECURE</span></p>
    </div>
    """, unsafe_allow_html=True)

    # ================= CLOUD =================
    if menu == "📁 Cloud":

        search = st.text_input("🔎 Search Files")
        uploaded = st.file_uploader("Upload File")

        if uploaded:
            path = save_file(user_folder, uploaded)
            backup_file(path, st.session_state.user)
            size = os.path.getsize(path)
            add_file_record(st.session_state.user, uploaded.name, path, size)
            st.success("File Uploaded Successfully")
            st.rerun()

        files = os.listdir(user_folder)

        for file in files:
            if search and search.lower() not in file.lower():
                continue

            file_path = os.path.join(user_folder, file)
            size = os.path.getsize(file_path)

            col1, col2, col3 = st.columns([4,1,1])

            col1.write(f"📄 {file}")

            percent = min(int((size/10_000_000)*100), 100)
            col1.progress(percent)

            with open(file_path, "rb") as f:
                col2.download_button("⬇ Download", f, file_name=file)

            if col3.button("❌ Delete", key=f"del_{file}"):
                delete_file(file_path)
                delete_file_record(st.session_state.user, file)
                st.rerun()

    # ================= ANALYTICS =================
    elif menu == "📊 Analytics":

        total = get_total_user_storage(st.session_state.user)
        limit = get_storage_limit(st.session_state.user)
        percent = (total/limit)*100 if limit else 0
        percent = min(int(percent), 100)

        col1, col2, col3 = st.columns(3)
        col1.metric("Used (MB)", round(total/(1024*1024),2))
        col2.metric("Limit (MB)", round(limit/(1024*1024),2))
        col3.metric("Usage %", percent)

        st.progress(percent)

        st.markdown("---")
        st.subheader("File Type Distribution")

        files = os.listdir(user_folder)
        extensions = [f.split(".")[-1] if "." in f else "other" for f in files]

        if extensions:
            count = Counter(extensions)
            fig, ax = plt.subplots()
            ax.pie(count.values(), labels=count.keys(), autopct="%1.1f%%")
            st.pyplot(fig)
        else:
            st.info("No data available")

        # 🔐 FIXED LOGIN HISTORY
        st.markdown("---")
        st.subheader("🔐 Recent Login Activity")

        conn = sqlite3.connect("database.db")

        login_df = pd.read_sql_query("""
            SELECT success,
                   CASE 
                       WHEN success = 1 THEN '✅ Success'
                       ELSE '❌ Failed'
                   END as Status,
                   time
            FROM login_attempts
            WHERE username = ?
            ORDER BY time DESC
            LIMIT 10
        """, conn, params=(st.session_state.user,))

        conn.close()

        if not login_df.empty:
            st.dataframe(login_df[["Status", "time"]], use_container_width=True)
        else:
            st.info("No login history available.")

    # ================= LARGE FILES =================
    elif menu == "📂 Large Files":
        large = get_large_files(user_folder, 10_000_000)
        if large:
            for f in large:
                st.warning(f)
        else:
            st.success("No Large Files")

    # ================= DUPLICATES =================
    elif menu == "🧬 Duplicates":
        dup = detect_duplicates(user_folder)
        if dup:
            for f in dup:
                st.error(f)
        else:
            st.success("No Duplicates Found")

    # ================= BACKUP =================
    elif menu == "🔄 Backup":

        backups = os.listdir(backup_folder)

        if backups:
            for file in backups:
                path = os.path.join(backup_folder, file)

                col1, col2 = st.columns(2)

                col1.write(file)

                with open(path, "rb") as f:
                    col1.download_button("⬇ Restore", f, file_name=file)

                if col2.button("🗑 Delete Permanently", key=f"perm_{file}"):
                    os.remove(path)
                    st.warning("Backup Deleted Permanently")
                    st.rerun()
        else:
            st.info("No Backups Available")

    # ================= ALERTS =================
    elif menu == "🚨 Alerts":

        st.subheader("🚨 Security Alert Center")

        username = st.session_state.user
        user_folder = os.path.join(STORAGE_PATH, username)

        total = get_total_user_storage(username)
        limit = get_storage_limit(username)

        if limit:
            usage_percent = (total / limit) * 100
            if 95 <= usage_percent < 100:
                create_alert(username, "🟠 WARNING: Storage usage above 95%")
            if usage_percent >= 100:
                create_alert(username, "🔴 CRITICAL: Storage limit exceeded!")

        large_files = get_large_files(user_folder, 10_000_000)
        if large_files:
            create_alert(username, f"📦 Large file detected: {len(large_files)} file(s)")

        duplicates = detect_duplicates(user_folder)
        if duplicates:
            create_alert(username, f"🧬 Duplicate files detected: {len(duplicates)} duplicate(s)")

        failed_attempts = get_failed_attempts(username)
        if failed_attempts >= 3:
            create_alert(username, "🔐 Multiple failed login attempts detected")

        alerts = get_alerts(username)

        if alerts:
            df = pd.DataFrame(alerts, columns=["Message", "Time"])
            st.dataframe(df, use_container_width=True)
        else:
            st.success("✅ System Secure — No Active Alerts")

    # ================= ADMIN PANEL =================
    elif menu == "👨‍💼 Admin Panel" and is_admin:

        conn = sqlite3.connect("database.db")

        st.subheader("Users (Secure View)")
        st.dataframe(pd.read_sql_query(
            "SELECT id, username, is_admin FROM users", conn))

        st.subheader("Login History")
        st.dataframe(pd.read_sql_query(
            "SELECT * FROM login_attempts ORDER BY time DESC", conn))

        conn.close()

    # ================= LOGOUT =================
    elif menu == "Logout":
        st.session_state.user = None
        st.rerun()


# ================= ROUTER =================
if st.session_state.user is None:
    option = st.sidebar.radio("Select", ["Login", "Register"])
    if option == "Login":
        login()
    else:
        register()
else:
    dashboard()