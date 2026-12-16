
import sqlite3
from datetime import datetime

DB_NAME = "mindpulse.db"


def create_table():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS emotion_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            journal_text TEXT,
            text_emotion TEXT,
            face_emotion TEXT,
            mood_score INTEGER,
            sleep_hours REAL,
            screen_time REAL,
            discordance_score REAL,
            wellness_score INTEGER,
            wellness_label TEXT
        )
    """)

    # Add new columns to an existing database without deleting old records
    cursor.execute("PRAGMA table_info(emotion_logs)")
    existing_columns = [
        column[1] for column in cursor.fetchall()
    ]

    if "wellness_score" not in existing_columns:
        cursor.execute(
            "ALTER TABLE emotion_logs ADD COLUMN wellness_score INTEGER"
        )

    if "wellness_label" not in existing_columns:
        cursor.execute(
            "ALTER TABLE emotion_logs ADD COLUMN wellness_label TEXT"
        )

    conn.commit()
    conn.close()


def save_log(
    journal_text,
    text_emotion,
    face_emotion,
    mood_score,
    sleep_hours,
    screen_time,
    discordance_score,
    wellness_score,
    wellness_label
):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO emotion_logs (
            timestamp,
            journal_text,
            text_emotion,
            face_emotion,
            mood_score,
            sleep_hours,
            screen_time,
            discordance_score,
            wellness_score,
            wellness_label
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        datetime.now().isoformat(),
        journal_text,
        text_emotion,
        face_emotion,
        mood_score,
        sleep_hours,
        screen_time,
        discordance_score,
        wellness_score,
        wellness_label
    ))

    conn.commit()
    conn.close()


def get_logs():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM emotion_logs
        ORDER BY timestamp DESC
    """)

    logs = cursor.fetchall()
    conn.close()

    return logs
