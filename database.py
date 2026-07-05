"""
database.py
מודול לניהול מסד הנתונים (SQLite) - שמירת דיווחים, הגדרות, ומצב שיחה פעיל.
"""

import sqlite3
import json
import os
from datetime import datetime
from zoneinfo import ZoneInfo

DB_PATH = os.environ.get("DATABASE_PATH", "baby_bot.db")
TZ = ZoneInfo("Asia/Jerusalem")

DEFAULT_SETTINGS = {
    "bottles": ["A", "B", "C"],
    "medicines": ["נורופן", "אקמול"],
    "vitamin_targets": ["אמא", "תינוק"],
}


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            details TEXT NOT NULL,
            reported_by TEXT,
            created_at TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS conversation_state (
            phone TEXT PRIMARY KEY,
            state TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)

    conn.commit()

    # אכלס הגדרות ברירת מחדל אם הן לא קיימות
    for key, value in DEFAULT_SETTINGS.items():
        cur.execute("SELECT 1 FROM settings WHERE key = ?", (key,))
        if cur.fetchone() is None:
            cur.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?)",
                (key, json.dumps(value, ensure_ascii=False)),
            )
    conn.commit()
    conn.close()


def now_str():
    return datetime.now(TZ).isoformat()


def add_entry(category, details, reported_by=None):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO entries (category, details, reported_by, created_at) VALUES (?, ?, ?, ?)",
        (category, json.dumps(details, ensure_ascii=False), reported_by, now_str()),
    )
    conn.commit()
    entry_id = cur.lastrowid
    conn.close()
    return entry_id


def get_entries(start=None, end=None):
    conn = get_connection()
    cur = conn.cursor()
    query = "SELECT * FROM entries WHERE 1=1"
    params = []
    if start:
        query += " AND created_at >= ?"
        params.append(start)
    if end:
        query += " AND created_at <= ?"
        params.append(end)
    query += " ORDER BY created_at ASC"
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    result = []
    for row in rows:
        result.append({
            "id": row["id"],
            "category": row["category"],
            "details": json.loads(row["details"]),
            "reported_by": row["reported_by"],
            "created_at": row["created_at"],
        })
    return result


def get_setting(key):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT value FROM settings WHERE key = ?", (key,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        return DEFAULT_SETTINGS.get(key)
    return json.loads(row["value"])


def set_setting(key, value):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO settings (key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, json.dumps(value, ensure_ascii=False)),
    )
    conn.commit()
    conn.close()


def get_state(phone):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT state FROM conversation_state WHERE phone = ?", (phone,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return json.loads(row["state"])


def set_state(phone, state):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO conversation_state (phone, state, updated_at) VALUES (?, ?, ?) "
        "ON CONFLICT(phone) DO UPDATE SET state = excluded.state, updated_at = excluded.updated_at",
        (phone, json.dumps(state, ensure_ascii=False), now_str()),
    )
    conn.commit()
    conn.close()


def clear_state(phone):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM conversation_state WHERE phone = ?", (phone,))
    conn.commit()
    conn.close()
