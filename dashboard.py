import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px

DB_NAME = "mindpulse.db"

st.set_page_config(
    page_title="MindPulse Dashboard",
    layout="wide"
)

st.title("🧠 MindPulse Emotional Insights Dashboard")

# Load data
conn = sqlite3.connect(DB_NAME)
df = pd.read_sql_query(
    "SELECT * FROM emotion_logs",
    conn
)
conn.close()

if df.empty:
    st.warning("No check-ins found yet. Run main.py first.")
else:

    # Convert timestamp
    df["timestamp"] = pd.to_datetime(df["timestamp"])

    # ==========================
    # Raw Data
    # ==========================

    st.subheader("Recent Check-ins")

    st.dataframe(
        df.sort_values(
            "timestamp",
            ascending=False
        ),
        use_container_width=True
    )

    # ==========================
    # Metrics
    # ==========================

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Average Mood",
            round(df["mood_score"].mean(), 2)
        )

    with col2:
        st.metric(
            "Average Sleep",
            round(df["sleep_hours"].mean(), 2)
        )

    with col3:
        st.metric(
            "Average Discordance",
            round(df["discordance_score"].mean(), 2)
        )

    # ==========================
    # Mood Trend
    # ==========================

    st.subheader("Mood Trend")

    fig_mood = px.line(
        df,
        x="timestamp",
        y="mood_score",
        markers=True,
        title="Mood Over Time"
    )

    st.plotly_chart(
        fig_mood,
        use_container_width=True
    )

    # ==========================
    # Discordance Trend
    # ==========================

    st.subheader("Discordance Trend")

    fig_discordance = px.line(
        df,
        x="timestamp",
        y="discordance_score",
        markers=True,
        title="Discordance Over Time"
    )

    st.plotly_chart(
        fig_discordance,
        use_container_width=True
    )

    # ==========================
    # Sleep vs Mood
    # ==========================

    st.subheader("Sleep vs Mood")

    fig_sleep = px.scatter(
        df,
        x="sleep_hours",
        y="mood_score",
        size="screen_time",
        hover_data=[
            "text_emotion",
            "face_emotion"
        ],
        title="Sleep vs Mood Relationship"
    )

    st.plotly_chart(
        fig_sleep,
        use_container_width=True
    )

    # ==========================
    # Emotion Distribution
    # ==========================

    st.subheader("Emotion Counts")

    emotion_counts = (
        df["text_emotion"]
        .value_counts()
        .reset_index()
    )

    emotion_counts.columns = [
        "emotion",
        "count"
    ]

    fig_emotions = px.bar(
        emotion_counts,
        x="emotion",
        y="count",
        title="Detected Text Emotions"
    )

    st.plotly_chart(
        fig_emotions,
        use_container_width=True
    )

    # ==========================
    # Recent Insights
    # ==========================

    st.subheader("Latest Emotional Snapshot")

    latest = df.sort_values(
        "timestamp",
        ascending=False
    ).iloc[0]

    st.info(
        f"""
        **Text Emotion:** {latest['text_emotion']}

        **Face Emotion:** {latest['face_emotion']}

        **Discordance Score:** {latest['discordance_score']}

        **Mood:** {latest['mood_score']}/10

        **Sleep:** {latest['sleep_hours']} hours
        """
    )