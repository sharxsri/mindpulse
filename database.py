
import sqlite3
import json
from datetime import datetime

DB_NAME = "mindpulse.db"


def create_table():
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS emotion_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                journal_text TEXT,
                text_emotion TEXT,
                face_emotion TEXT,
                fused_emotion TEXT,
                text_vector TEXT,
                face_vector TEXT,
                fused_vector TEXT,
                similarity_score REAL,
                mood_score INTEGER,
                sleep_hours REAL,
                screen_time REAL,
                discordance_score REAL,
                wellness_score INTEGER,
                wellness_label TEXT,
                facial_samples TEXT
            )
        """)

        cursor.execute("PRAGMA table_info(emotion_logs)")
        existing_columns = [column[1] for column in cursor.fetchall()]

        new_columns = {
            "wellness_score": "INTEGER",
            "wellness_label": "TEXT",
            "fused_emotion": "TEXT",
            "text_vector": "TEXT",
            "face_vector": "TEXT",
            "fused_vector": "TEXT",
            "similarity_score": "REAL",
            "facial_samples": "TEXT"
        }

        for column, data_type in new_columns.items():
            if column not in existing_columns:
                cursor.execute(
                    f"ALTER TABLE emotion_logs ADD COLUMN {column} {data_type}"
                )


def save_checkin_log(
    journal_text,
    text_emotion,
    face_emotion,
    fused_emotion,
    text_vector,
    face_vector,
    fused_vector,
    similarity_score,
    mood_score,
    sleep_hours,
    screen_time,
    discordance_score,
    wellness_score,
    wellness_label,
    facial_samples=None
):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            INSERT INTO emotion_logs (
                timestamp,
                journal_text,
                text_emotion,
                face_emotion,
                fused_emotion,
                text_vector,
                face_vector,
                fused_vector,
                similarity_score,
                mood_score,
                sleep_hours,
                screen_time,
                discordance_score,
                wellness_score,
                wellness_label,
                facial_samples
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            datetime.now().isoformat(),
            journal_text,
            text_emotion,
            face_emotion,
            fused_emotion,
            json.dumps(text_vector) if text_vector is not None else None,
            json.dumps(face_vector) if face_vector is not None else None,
            json.dumps(fused_vector) if fused_vector is not None else None,
            similarity_score,
            mood_score,
            sleep_hours,
            screen_time,
            discordance_score,
            wellness_score,
            wellness_label,
            json.dumps(facial_samples) if facial_samples is not None else None
        ))


def save_log(
    journal_text,
    text_emotion,
    face_emotion,
    fused_emotion,
    text_vector,
    face_vector,
    fused_vector,
    similarity_score,
    mood_score,
    sleep_hours,
    screen_time,
    discordance_score,
    wellness_score,
    wellness_label
):
    save_checkin_log(
        journal_text,
        text_emotion,
        face_emotion,
        fused_emotion,
        text_vector,
        face_vector,
        fused_vector,
        similarity_score,
        mood_score,
        sleep_hours,
        screen_time,
        discordance_score,
        wellness_score,
        wellness_label
    )


def save_text_log(journal_text, text_emotion, text_vector):
    save_checkin_log(
        journal_text, text_emotion,
        None, None,
        text_vector, None, None,
        None, None, None, None,
        None, None, None
    )



def get_logs():
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM emotion_logs
            ORDER BY timestamp DESC
        """)

        return [dict(row) for row in cursor.fetchall()]
