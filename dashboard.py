
import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px

DB_NAME = "mindpulse.db"

st.set_page_config(
    page_title="MindPulse Dashboard",
    page_icon="🧠",
    layout="wide"
)

st.title("MindPulse Emotional Insights Dashboard")
st.caption("Your personal journal, mood and wellness patterns.")

# Load data
conn = sqlite3.connect(DB_NAME)

df = pd.read_sql_query(
    "SELECT * FROM emotion_logs",
    conn
)

conn.close()

# Support older database column names
df.rename(
    columns={
        "dominant_text_emotion": "text_emotion",
        "dominant_face_emotion": "face_emotion"
    },
    inplace=True
)

if df.empty:
    st.warning("No check-ins found yet. Run main.py first.")

else:
    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        errors="coerce"
    )

    df = df.dropna(subset=["timestamp"])
    df = df.sort_values("timestamp")

    if df.empty:
        st.warning("No valid check-in timestamps found.")

    else:
        # Metrics
      
        st.subheader("Your Overview")

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric(
                "Average Mood",
                f"{df['mood_score'].mean():.1f}/10"
            )

        with col2:
            st.metric(
                "Average Sleep",
                f"{df['sleep_hours'].mean():.1f} hrs"
            )

        with col3:
            st.metric(
                "Average Discordance",
                f"{df['discordance_score'].mean():.2f}"
            )

        with col4:
            st.metric(
                "Latest Wellness Score",
                f"{df['wellness_score'].iloc[-1]}/100"
                if pd.notna(df['wellness_score'].iloc[-1])
                else "Not available"
            )


        st.divider()

        # Mood Trend
        st.subheader("Mood Trend")

        fig_mood = px.line(
            df,
            x="timestamp",
            y="mood_score",
            markers=True,
            title="Mood Over Time",
            range_y=[0, 10]
        )

        st.plotly_chart(
            fig_mood,
            use_container_width=True
        )

        # Wellness Score Trend
        st.subheader("Wellness Strain Trend")

        wellness_df = df.dropna(subset=["wellness_score"])

        if not wellness_df.empty:
            fig_wellness = px.line(
                wellness_df,
                x="timestamp",
                y="wellness_score",
                markers=True,
                title="Wellness Score Over Time",
                range_y=[0, 100]
            )

            st.plotly_chart(
                fig_wellness,
                use_container_width=True
            )
        else:
            st.info("No wellness scores available yet.")


        # Sleep Trend
        st.subheader("Sleep Patterns")

        fig_sleep = px.line(
            df,
            x="timestamp",
            y="sleep_hours",
            markers=True,
            title="Sleep Hours Over Time"
        )

        st.plotly_chart(
            fig_sleep,
            use_container_width=True
        )

        # Discordance Trend
        st.subheader("Text and Facial Signal Comparison")

        fig_discordance = px.line(
            df,
            x="timestamp",
            y="discordance_score",
            markers=True,
            title="Signal Discordance Over Time"
        )

        st.plotly_chart(
            fig_discordance,
            use_container_width=True
        )

        # Sleep vs Mood
        st.subheader("Sleep vs Mood")

        fig_relationship = px.scatter(
            df,
            x="sleep_hours",
            y="mood_score",
            size="screen_time",
            hover_data=["text_emotion", "face_emotion"],
            title="Sleep and Mood Relationship"
        )

        st.plotly_chart(
            fig_relationship,
            use_container_width=True
        )

        # Text Emotion Distribution
        st.subheader("Text Emotion Distribution")

        emotion_counts = (
            df["text_emotion"]
            .value_counts()
            .reset_index()
        )

        emotion_counts.columns = ["emotion", "count"]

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

        # Face Emotion Distribution
        st.subheader("Facial Emotion Distribution")

        face_counts = (
            df["face_emotion"]
            .value_counts()
            .reset_index()
        )

        face_counts.columns = ["emotion", "count"]

        fig_face = px.bar(
            face_counts,
            x="emotion",
            y="count",
            title="Detected Facial Expressions"
        )

        st.plotly_chart(
            fig_face,
            use_container_width=True
        )

        
        # Latest Check-in
        st.divider()
        st.subheader("Latest Check-in")

        latest = df.iloc[-1]

        col1, col2 = st.columns(2)

        with col1:
            st.write("**Text Emotion:**", latest["text_emotion"])
            st.write("**Facial Expression:**", latest["face_emotion"])
            st.write("**Mood Score:**", f"{latest['mood_score']}/10")

            st.write(
                "**Wellness Level:**",
                latest["wellness_label"]
            )

        with col2:
            st.write("**Sleep:**", f"{latest['sleep_hours']} hours")
            st.write("**Screen Time:**", f"{latest['screen_time']} hours")
            st.write("**Discordance:**", latest["discordance_score"])

        st.caption(
            "These are estimated signals and self-reported patterns, "
            "not clinical assessments or diagnoses."
        )
