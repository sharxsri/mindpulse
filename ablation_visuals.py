
import sqlite3
import pandas as pd
import plotly.express as px

DB_NAME = "mindpulse.db"


def load_data():
    conn = sqlite3.connect(DB_NAME)

    df = pd.read_sql_query("""
        SELECT
            id,
            text_emotion,
            face_emotion,
            fused_emotion,
            mood_score,
            sleep_hours,
            screen_time,
            wellness_score
        FROM emotion_logs
        ORDER BY id
    """, conn)

    conn.close()

    return df


def create_charts():
    df = load_data()

    # Keep only records with complete fusion and wellness results
    complete_df = df.dropna(
        subset=[
            "text_emotion",
            "face_emotion",
            "fused_emotion",
            "wellness_score",
            "mood_score",
            "sleep_hours",
            "screen_time"
        ]
    ).copy()

    if complete_df.empty:
        print("No complete records available for visualization.")
        return

    print("\n========== MINDPULSE VISUAL ANALYSIS ==========")
    print("Complete records:", len(complete_df))

    # Chart 1: Emotion comparison
    emotion_df = complete_df.melt(
        id_vars=["id"],
        value_vars=[
            "text_emotion",
            "face_emotion",
            "fused_emotion"
        ],
        var_name="Model",
        value_name="Emotion"
    )

    emotion_df["Model"] = emotion_df["Model"].map({
        "text_emotion": "Text Only",
        "face_emotion": "Face Only",
        "fused_emotion": "Text + Face"
    })

    fig1 = px.histogram(
        emotion_df,
        x="Emotion",
        color="Model",
        barmode="group",
        title="Emotion Prediction Comparison",
        labels={
            "Emotion": "Predicted Emotion",
            "count": "Number of Check-ins"
        }
    )

    fig1.show()

    # Calculate behavioural-only strain
    def behavior_score(row):
        risk = 0

        if row["mood_score"] <= 3:
            risk += 25
        elif row["mood_score"] <= 5:
            risk += 15
        elif row["mood_score"] <= 7:
            risk += 8

        if row["sleep_hours"] < 5:
            risk += 25
        elif row["sleep_hours"] < 6:
            risk += 18
        elif row["sleep_hours"] < 7:
            risk += 10

        if row["screen_time"] > 10:
            risk += 20
        elif row["screen_time"] > 8:
            risk += 12
        elif row["screen_time"] > 6:
            risk += 6

        return min(risk, 100)

    complete_df["Behavior Only"] = complete_df.apply(
        behavior_score,
        axis=1
    )

    # Chart 2: Behaviour-only vs full wellness score
    score_df = complete_df.melt(
        id_vars=["id"],
        value_vars=[
            "Behavior Only",
            "wellness_score"
        ],
        var_name="Configuration",
        value_name="Strain Score"
    )

    score_df["Configuration"] = score_df["Configuration"].replace({
        "wellness_score": "Full MindPulse"
    })

    fig2 = px.bar(
        score_df,
        x="id",
        y="Strain Score",
        color="Configuration",
        barmode="group",
        title="Behaviour-Only vs Full MindPulse Strain",
        labels={
            "id": "Check-in ID",
            "Strain Score": "Wellness Strain Score"
        }
    )

    fig2.update_yaxes(range=[0, 100])
    fig2.show()

    print("\nVisual comparison completed.")


if __name__ == "__main__":
    create_charts()
