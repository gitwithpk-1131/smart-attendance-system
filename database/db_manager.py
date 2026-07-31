"""
SQLite database layer: student registry and attendance records.
"""

import sqlite3
from datetime import datetime, timedelta
from config import DB_PATH, DUPLICATE_WINDOW_MINUTES


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            department TEXT,
            registered_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT NOT NULL,
            name TEXT NOT NULL,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            FOREIGN KEY (student_id) REFERENCES students (student_id)
        )
    """)
    conn.commit()
    conn.close()


# --- Students ------------------------------------------------------------

def add_student(student_id: str, name: str, department: str = ""):
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO students (student_id, name, department, registered_at) VALUES (?, ?, ?, ?)",
            (student_id, name, department, datetime.now().isoformat(timespec="seconds")),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False  # student_id already exists
    finally:
        conn.close()


def get_all_students():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM students ORDER BY name").fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_student(student_id: str):
    conn = get_connection()
    row = conn.execute("SELECT * FROM students WHERE student_id = ?", (student_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def delete_student(student_id: str):
    conn = get_connection()
    conn.execute("DELETE FROM students WHERE student_id = ?", (student_id,))
    conn.commit()
    conn.close()


# --- Attendance ------------------------------------------------------------

def mark_attendance(student_id: str, name: str) -> bool:
    """
    Records an attendance entry, unless the same student was already
    marked within the duplicate-prevention window. Returns True if a
    new attendance record was created, False if it was a duplicate.
    """
    now = datetime.now()
    today = now.strftime("%Y-%m-%d")

    conn = get_connection()
    recent = conn.execute(
        """SELECT timestamp FROM attendance
           WHERE student_id = ? AND date = ?
           ORDER BY id DESC LIMIT 1""",
        (student_id, today),
    ).fetchone()

    if recent:
        last_time = datetime.fromisoformat(recent["timestamp"])
        if now - last_time < timedelta(minutes=DUPLICATE_WINDOW_MINUTES):
            conn.close()
            return False  # duplicate within window, skip

    conn.execute(
        "INSERT INTO attendance (student_id, name, date, time, timestamp) VALUES (?, ?, ?, ?, ?)",
        (student_id, name, today, now.strftime("%H:%M:%S"), now.isoformat(timespec="seconds")),
    )
    conn.commit()
    conn.close()
    return True


def was_marked_today(student_id: str) -> bool:
    today = datetime.now().strftime("%Y-%m-%d")
    conn = get_connection()
    row = conn.execute(
        "SELECT id FROM attendance WHERE student_id = ? AND date = ? LIMIT 1",
        (student_id, today),
    ).fetchone()
    conn.close()
    return row is not None


def get_attendance_by_date(date: str):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM attendance WHERE date = ? ORDER BY time", (date,)
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_attendance_by_student(student_id: str):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM attendance WHERE student_id = ? ORDER BY date DESC, time DESC",
        (student_id,),
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_attendance_range(start_date: str, end_date: str):
    conn = get_connection()
    rows = conn.execute(
        """SELECT * FROM attendance WHERE date BETWEEN ? AND ?
           ORDER BY date, time""",
        (start_date, end_date),
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_dashboard_stats():
    conn = get_connection()
    total_students = conn.execute("SELECT COUNT(*) AS c FROM students").fetchone()["c"]
    today = datetime.now().strftime("%Y-%m-%d")
    present_today = conn.execute(
        "SELECT COUNT(DISTINCT student_id) AS c FROM attendance WHERE date = ?", (today,)
    ).fetchone()["c"]
    conn.close()
    return {
        "total_students": total_students,
        "present_today": present_today,
        "absent_today": max(total_students - present_today, 0),
    }
