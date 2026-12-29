import re
import sqlite3
from datetime import datetime

from database import DB_NAME


def create_chat_table():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS chat_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                role TEXT,
                content TEXT
            )
        """)


def save_exchange(user_message, reply):
    now = datetime.now().isoformat()

    with sqlite3.connect(DB_NAME) as conn:
        conn.executemany(
            "INSERT INTO chat_messages (timestamp, role, content) VALUES (?, ?, ?)",
            [(now, "user", user_message), (now, "assistant", reply)]
        )


def get_messages(limit=50):
    with sqlite3.connect(DB_NAME) as conn:
        rows = conn.execute(
            "SELECT role, content FROM chat_messages ORDER BY id DESC LIMIT ?",
            (limit,)
        ).fetchall()

    return [{"role": role, "content": content} for role, content in reversed(rows)]


def delete_messages():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("DELETE FROM chat_messages")


THEMES = {
    "Stress": ["stress", "stressed", "overwhelmed", "pressure", "exhausted", "pareshan", "tension"],
    "Worry": ["anxious", "anxiety", "nervous", "worried", "overthinking", "panic", "darr"],
    "Low mood": ["sad", "lonely", "unhappy", "crying", "cried", "upset", "failure", "udaas", "rona"],
    "Anger": ["angry", "frustrated", "irritated", "annoyed", "gussa"],
    "Sleep": ["sleep", "insomnia", "tired", "neend"],
    "Studies": ["exam", "exams", "study", "studies", "assignment", "deadline", "padhai", "padha"]
}

COMMON_WORDS = {
    "this", "that", "with", "have", "feel", "feeling", "very", "today", "what",
    "about", "just", "like", "really", "from", "want", "been", "they", "there",
    "when", "because", "nahi", "yaar", "kuch", "bhi", "raha", "rahi"
}


def words(text):
    return set(re.findall(r"[a-z]+", text.lower()))


def keywords(text):
    return {word for word in words(text) if len(word) > 3 and word not in COMMON_WORDS}


def get_context(message):
    recent = get_messages(limit=4)
    wanted = keywords(message)

    with sqlite3.connect(DB_NAME) as conn:
        rows = conn.execute(
            "SELECT content FROM chat_messages WHERE role = 'user' ORDER BY id DESC LIMIT 300"
        ).fetchall()

    recent_text = {item["content"] for item in recent}
    scored = [
        (len(wanted & keywords(content)), content)
        for (content,) in rows
        if content not in recent_text
    ]
    scored = sorted((item for item in scored if item[0] > 0), key=lambda item: -item[0])
    older = [{"role": "user", "content": content[:300]} for _, content in scored[:2]]

    return older + recent


def get_themes(start="", end=""):
    with sqlite3.connect(DB_NAME) as conn:
        rows = conn.execute(
            "SELECT timestamp, content FROM chat_messages WHERE role = 'user'"
        ).fetchall()

    days = {theme: set() for theme in THEMES}

    for timestamp, content in rows:
        day = timestamp[:10]

        if (start and day < start) or (end and day > end):
            continue

        found = words(content)

        for theme, terms in THEMES.items():
            if found & set(terms):
                days[theme].add(day)

    return [
        {"theme": theme, "days": len(found_days)}
        for theme, found_days in days.items()
        if found_days
    ]