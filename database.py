import sqlite3
import bcrypt
from datetime import datetime

DB = "database.db"


# ---------------- CONNECTION ---------------- #

def get_connection():
    return sqlite3.connect(DB)


# ---------------- INITIALIZE DATABASE ---------------- #

def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    # ---------------- USERS TABLE ---------------- #
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password BLOB NOT NULL,
        storage_limit INTEGER DEFAULT 50000000,
        is_admin INTEGER DEFAULT 0
    )
    """)

    # ---------------- FILES TABLE ---------------- #
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS files (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        filename TEXT,
        filepath TEXT,
        size INTEGER,
        upload_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # ---------------- ALERTS TABLE ---------------- #
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS alerts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        message TEXT,
        time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # ---------------- LOGIN ATTEMPTS TABLE ---------------- #
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS login_attempts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        success INTEGER,
        time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    conn.commit()

    # ---------------- AUTO CREATE SECURE ADMIN ---------------- #
    cursor.execute("SELECT * FROM users WHERE username='admin'")
    admin_exists = cursor.fetchone()

    if not admin_exists:
        hashed = bcrypt.hashpw("admin123".encode(), bcrypt.gensalt())
        cursor.execute(
            "INSERT INTO users (username, password, is_admin) VALUES (?, ?, ?)",
            ("admin", hashed, 1)
        )
        conn.commit()

    conn.close()


# ---------------- PASSWORD SECURITY ---------------- #

def hash_password(password):
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt())


def verify_password(password, hashed):
    return bcrypt.checkpw(password.encode(), hashed)


# ---------------- USER FUNCTIONS ---------------- #

def register_user(username, password, is_admin=0):
    conn = get_connection()
    cursor = conn.cursor()

    try:
        hashed = hash_password(password)
        cursor.execute(
            "INSERT INTO users (username, password, is_admin) VALUES (?, ?, ?)",
            (username, hashed, is_admin)
        )
        conn.commit()
        return True
    except:
        return False
    finally:
        conn.close()


def login_user(username, password):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT password FROM users WHERE username=?", (username,))
    data = cursor.fetchone()

    conn.close()

    if data:
        return verify_password(password, data[0])
    return False


def is_admin_user(username):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT is_admin FROM users WHERE username=?", (username,))
    data = cursor.fetchone()

    conn.close()

    if data and data[0] == 1:
        return True
    return False


def get_storage_limit(username):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT storage_limit FROM users WHERE username=?", (username,))
    data = cursor.fetchone()

    conn.close()

    if data:
        return data[0]
    return 50000000  # default 50MB


# ---------------- FILE TRACKING ---------------- #

def add_file_record(username, filename, filepath, size):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO files (username, filename, filepath, size)
        VALUES (?, ?, ?, ?)
    """, (username, filename, filepath, size))

    conn.commit()
    conn.close()


def delete_file_record(username, filename):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM files
        WHERE username=? AND filename=?
    """, (username, filename))

    conn.commit()
    conn.close()


def get_user_files(username):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT filename, size, upload_time
        FROM files
        WHERE username=?
    """, (username,))

    data = cursor.fetchall()
    conn.close()
    return data


def get_total_user_storage(username):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT SUM(size)
        FROM files
        WHERE username=?
    """, (username,))

    total = cursor.fetchone()[0]
    conn.close()

    return total if total else 0


# ---------------- ALERT SYSTEM ---------------- #

def create_alert(username, message):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO alerts (username, message)
        VALUES (?, ?)
    """, (username, message))

    conn.commit()
    conn.close()


def get_alerts(username):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT message, time
        FROM alerts
        WHERE username=?
        ORDER BY time DESC
    """, (username,))

    data = cursor.fetchall()
    conn.close()
    return data


def get_all_alerts():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT username, message, time
        FROM alerts
        ORDER BY time DESC
    """)

    data = cursor.fetchall()
    conn.close()
    return data


# ---------------- LOGIN ATTEMPT TRACKING ---------------- #

def log_login_attempt(username, success):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO login_attempts (username, success)
        VALUES (?, ?)
    """, (username, success))

    conn.commit()
    conn.close()


# ✅ Count failed attempts in last 5 minutes (anti-brute force)
def get_failed_attempts(username):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT COUNT(*)
        FROM login_attempts
        WHERE username=?
        AND success=0
        AND time >= datetime('now', '-5 minutes')
    """, (username,))

    count = cursor.fetchone()[0]
    conn.close()
    return count


# Only admin should clear this manually
def reset_login_attempts(username):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM login_attempts
        WHERE username=?
    """, (username,))

    conn.commit()
    conn.close()


# Full login history
def get_login_history(username=None):
    conn = get_connection()
    cursor = conn.cursor()

    if username:
        cursor.execute("""
            SELECT username, success, time
            FROM login_attempts
            WHERE username=?
            ORDER BY time DESC
        """, (username,))
    else:
        cursor.execute("""
            SELECT username, success, time
            FROM login_attempts
            ORDER BY time DESC
        """)

    data = cursor.fetchall()
    conn.close()
    return data