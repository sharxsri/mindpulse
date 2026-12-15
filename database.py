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
            discordance_score REAL
        )
    """)

    conn.commit()
    conn.close()


def save_log(journal_text, text_emotion, face_emotion, mood_score, sleep_hours, screen_time, discordance_score):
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
            discordance_score
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        datetime.now().isoformat(),
        journal_text,
        text_emotion,
        face_emotion,
        mood_score,
        sleep_hours,
        screen_time,
        discordance_score
    ))

    conn.commit()
    conn.close()


create_table()

save_log(
    journal_text="I feel tired but I am trying to stay okay.",
    text_emotion="sadness",
    face_emotion="neutral",
    mood_score=5,
    sleep_hours=6,
    screen_time=8,
    discordance_score=0.42
)

print("Data saved successfully.")