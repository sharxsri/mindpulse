
import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px

from insights import generate_insights

DB_NAME = "mindpulse.db"

st.set_page_config(
    page_title="MindPulse Dashboard",
    page_icon="🧠",
    layout="wide"
)

st.title("MindPulse Emotional Insights Dashboard")
st.caption("Your personal journal, mood and wellness patterns.")

# ---------------- LOAD DATA ----------------

conn = sqlite3.connect(DB_NAME)

df = pd.read_sql_query(
    "SELECT * FROM emotion_logs",
    conn
)

conn.close()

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

        # ---------------- OVERVIEW ----------------

        st.subheader("Your Overview")

        latest = df.iloc[-1]

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            avg_mood = df["mood_score"].mean()
            st.metric(
                "Average Mood",
                f"{avg_mood:.1f}/10"
                if pd.notna(avg_mood) else "N/A"
            )

        with col2:
            avg_sleep = df["sleep_hours"].mean()
            st.metric(
                "Average Sleep",
                f"{avg_sleep:.1f} hrs"
                if pd.notna(avg_sleep) else "N/A"
            )

        with col3:
            avg_discordance = df["discordance_score"].mean()
            st.metric(
                "Average Discordance",
                f"{avg_discordance:.2f}"
                if pd.notna(avg_discordance) else "N/A"
            )

        with col4:
            st.metric(
                "Latest Wellness Score",
                f"{latest['wellness_score']}/100"
                if pd.notna(latest["wellness_score"])
                else "Not available"
            )

        st.divider()

        # ---------------- MOOD TREND ----------------

        st.subheader("Mood Trend")

        fig_mood = px.line(
            df,
            x="timestamp",
            y="mood_score",
            markers=True,
            title="Mood Over Time",
            range_y=[0, 10]
        )

        st.plotly_chart(fig_mood, width="stretch")

        # ---------------- WELLNESS TREND ----------------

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

            st.plotly_chart(fig_wellness, width="stretch")
        else:
            st.info("No wellness scores available yet.")

        # ---------------- SLEEP TREND ----------------

        st.subheader("Sleep Patterns")

        fig_sleep = px.line(
            df,
            x="timestamp",
            y="sleep_hours",
            markers=True,
            title="Sleep Hours Over Time"
        )

        st.plotly_chart(fig_sleep, width="stretch")

        # ---------------- DISCORDANCE ----------------

        st.subheader("Text and Facial Signal Comparison")

        discordance_df = df.dropna(
            subset=["discordance_score"]
        )

        if not discordance_df.empty:
            fig_discordance = px.line(
                discordance_df,
                x="timestamp",
                y="discordance_score",
                markers=True,
                title="Signal Discordance Over Time",
                range_y=[0, 1]
            )

            st.plotly_chart(fig_discordance, width="stretch")
        else:
            st.info("No discordance data available.")

        # ---------------- SLEEP VS MOOD ----------------

        st.subheader("Sleep vs Mood")

        relationship_df = df.dropna(
            subset=["sleep_hours", "mood_score", "screen_time"]
        )

        if not relationship_df.empty:
            fig_relationship = px.scatter(
                relationship_df,
                x="sleep_hours",
                y="mood_score",
                size="screen_time",
                hover_data=["text_emotion", "face_emotion"],
                title="Sleep and Mood Relationship"
            )

            st.plotly_chart(fig_relationship, width="stretch")
        else:
            st.info("Not enough data for this comparison.")

        # ---------------- TEXT EMOTION ----------------

        st.subheader("Text Emotion Distribution")

        emotion_counts = (
            df["text_emotion"]
            .dropna()
            .value_counts()
            .rename_axis("emotion")
            .reset_index(name="count")
        )

        if not emotion_counts.empty:
            fig_emotions = px.bar(
                emotion_counts,
                x="emotion",
                y="count",
                title="Detected Text Emotions"
            )

            st.plotly_chart(fig_emotions, width="stretch")
        else:
            st.info("No text emotion data available.")

        # ---------------- FACE EMOTION ----------------

        st.subheader("Facial Emotion Distribution")

        face_counts = (
            df["face_emotion"]
            .dropna()
            .value_counts()
            .rename_axis("emotion")
            .reset_index(name="count")
        )

        if not face_counts.empty:
            fig_face = px.bar(
                face_counts,
                x="emotion",
                y="count",
                title="Detected Facial Expressions"
            )

            st.plotly_chart(fig_face, width="stretch")
        else:
            st.info("No facial emotion data available.")

        # ---------------- ABLATION STUDY ----------------

        st.divider()
        st.header("Model Comparison: Ablation Study")

        st.caption(
            "Exploring how different input combinations affect "
            "MindPulse predictions and wellness scores."
        )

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
            st.info(
                "Complete records are needed to display "
                "the ablation comparison."
            )

        else:

            st.write(
                f"Complete check-ins available: {len(complete_df)}"
            )

            # Chart 1: Emotion prediction comparison

            st.subheader("1. Emotion Prediction Comparison")

            emotion_df = complete_df.melt(
                id_vars=["id"],
                value_vars=[
                    "text_emotion",
                    "face_emotion",
                    "fused_emotion"
                ],
                var_name="Configuration",
                value_name="Emotion"
            )

            emotion_df["Configuration"] = emotion_df[
                "Configuration"
            ].map({
                "text_emotion": "Text Only",
                "face_emotion": "Face Only",
                "fused_emotion": "Text + Face"
            })

            fig_ablation_emotion = px.histogram(
                emotion_df,
                x="Emotion",
                color="Configuration",
                barmode="group",
                title="Emotion Predictions Across Configurations"
            )

            st.plotly_chart(
                fig_ablation_emotion,
                width="stretch"
            )

            # Behaviour-only scoring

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

            # Chart 2: Wellness score comparison

            st.subheader("2. Behaviour-Only vs Full MindPulse")

            score_df = complete_df.melt(
                id_vars=["id"],
                value_vars=[
                    "Behavior Only",
                    "wellness_score"
                ],
                var_name="Configuration",
                value_name="Strain Score"
            )

            score_df["Configuration"] = score_df[
                "Configuration"
            ].replace({
                "wellness_score": "Full MindPulse"
            })

            fig_ablation_score = px.bar(
                score_df,
                x="id",
                y="Strain Score",
                color="Configuration",
                barmode="group",
                title="Wellness Strain Score Comparison",
                labels={"id": "Check-in ID"}
            )

            fig_ablation_score.update_yaxes(range=[0, 100])

            st.plotly_chart(
                fig_ablation_score,
                width="stretch"
            )

            # Chart 3: Text-face agreement

            st.subheader("3. Text and Face Prediction Agreement")

            complete_df["Prediction Agreement"] = (
                complete_df["text_emotion"]
                == complete_df["face_emotion"]
            )

            agreement_counts = (
                complete_df["Prediction Agreement"]
                .map({
                    True: "Same Prediction",
                    False: "Different Predictions"
                })
                .value_counts()
                .rename_axis("Result")
                .reset_index(name="Check-ins")
            )

            fig_agreement = px.pie(
                agreement_counts,
                names="Result",
                values="Check-ins",
                title="Text and Face Prediction Agreement"
            )

            st.plotly_chart(
                fig_agreement,
                width="stretch"
            )

            st.caption(
                "These charts describe prediction patterns, not model "
                "accuracy. Accuracy requires labelled evaluation data."
            )

        # ---------------- LATEST CHECK-IN ----------------

        st.divider()
        st.subheader("Latest Check-in")

        col1, col2 = st.columns(2)

        with col1:
            st.write("**Text Emotion:**", latest["text_emotion"])
            st.write("**Facial Expression:**", latest["face_emotion"])
            st.write("**Mood Score:**", f"{latest['mood_score']}/10")
            st.write(
                "**Wellness Level:**",
                latest["wellness_label"]
                if pd.notna(latest["wellness_label"])
                else "Not available"
            )

        with col2:
            st.write("**Sleep:**", f"{latest['sleep_hours']} hours")
            st.write("**Screen Time:**", f"{latest['screen_time']} hours")
            st.write(
                "**Discordance:**",
                latest["discordance_score"]
                if pd.notna(latest["discordance_score"])
                else "Not available"
            )

        st.caption(
            "These are estimated signals and self-reported patterns, "
            "not clinical assessments or diagnoses."
        )

        # ---------------- PERSONALIZED INSIGHTS ----------------

        st.divider()
        st.subheader("Personalized Insights")

        required_fields = [
            "mood_score",
            "sleep_hours",
            "screen_time",
            "discordance_score",
            "wellness_score"
        ]

        if latest[required_fields].notna().all():

            dashboard_insights = generate_insights(
                mood=latest["mood_score"],
                sleep=latest["sleep_hours"],
                screen_time=latest["screen_time"],
                discordance=latest["discordance_score"],
                burnout_score=latest["wellness_score"]
            )

            for insight in dashboard_insights:
                st.info(insight)

        else:
            st.info(
                "Complete data is not available for personalized insights."
            )
