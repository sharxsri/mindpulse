
import sqlite3
from burnout_engine import risk_label

DB_NAME = "mindpulse.db"


def calculate_behavior_only(mood, sleep, screen_time):
    risk = 0

    if mood <= 3:
        risk += 25
    elif mood <= 5:
        risk += 15
    elif mood <= 7:
        risk += 8

    if sleep < 5:
        risk += 25
    elif sleep < 6:
        risk += 18
    elif sleep < 7:
        risk += 10

    if screen_time > 10:
        risk += 20
    elif screen_time > 8:
        risk += 12
    elif screen_time > 6:
        risk += 6

    return min(risk, 100)


def run_ablation():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            id,
            timestamp,
            text_emotion,
            face_emotion,
            fused_emotion,
            mood_score,
            sleep_hours,
            screen_time,
            wellness_score
        FROM emotion_logs
        ORDER BY timestamp DESC
    """)

    records = cursor.fetchall()
    conn.close()

    if not records:
        print("No check-in records found. Run main.py first.")
        return

    complete_records = 0
    incomplete_records = 0

    print("\n========== MINDPULSE ABLATION STUDY ==========\n")
    print("Total check-ins analysed:", len(records))

    for record in records:

        print("\n----------------------------------------------")
        print("Check-in ID:", record["id"])
        print("Date:", record["timestamp"])

        print("\nCONFIGURATION 1: TEXT ONLY")
        print("Emotion:", record["text_emotion"] or "Unavailable")

        print("\nCONFIGURATION 2: FACE ONLY")
        print("Emotion:", record["face_emotion"] or "Unavailable")

        print("\nCONFIGURATION 3: BEHAVIOURAL INPUTS ONLY")

        behavior_inputs = [
            record["mood_score"],
            record["sleep_hours"],
            record["screen_time"]
        ]

        if all(value is not None for value in behavior_inputs):
            behavior_score = calculate_behavior_only(*behavior_inputs)

            print("Strain Score:", behavior_score)
            print("Strain Level:", risk_label(behavior_score))
        else:
            print("Unavailable: Missing behavioural data.")

        print("\nCONFIGURATION 4: TEXT + FACE")
        print("Fused Emotion:", record["fused_emotion"] or "Unavailable (legacy record)")

        print("\nCONFIGURATION 5: FULL MINDPULSE")

        if record["fused_emotion"] is not None and record["wellness_score"] is not None:
            print("Fused Emotion:", record["fused_emotion"])
            print("Wellness Strain Score:", record["wellness_score"])
            print("Wellness Level:", risk_label(record["wellness_score"]))
            complete_records += 1
        else:
            print("Incomplete legacy record: Full results unavailable.")
            incomplete_records += 1

    print("\n========== STUDY SUMMARY ==========")
    print("Total records:", len(records))
    print("Complete records:", complete_records)
    print("Incomplete older records:", incomplete_records)
    print("\nStudy completed.")


if __name__ == "__main__":
    run_ablation()
