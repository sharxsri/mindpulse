
import streamlit as st
import numpy as np
import cv2

from PIL import Image
from deepface import DeepFace

from main import analyze_text_emotion, FACE_TO_TEXT_MAP, EMOTION_ORDER
from fusion import fuse_emotions

from burnout_engine import calculate_burnout_risk, risk_label
from insights import generate_insights

from database import create_table


st.set_page_config(
    page_title="MindPulse",
    page_icon="🧠",
    layout="centered"
)

create_table()

st.title("MindPulse")
st.caption("Understand your daily emotional and wellness patterns.")

st.divider()

st.subheader("Daily Check-in")

journal_text = st.text_area(
    "How was your day?",
    placeholder="Write anything that's on your mind...",
    height=150
)

st.subheader("Daily Habits")

mood_score = st.slider(
    "How would you rate your mood today?",
    1, 10, 5
)

sleep_hours = st.number_input(
    "Hours of sleep last night",
    0.0, 24.0, 7.0, step=0.5
)

screen_time = st.number_input(
    "Screen time today (hours)",
    0.0, 24.0, 5.0, step=0.5
)

st.divider()

st.subheader("Facial Expression Check")

st.caption(
    "Optional: capture an image for facial expression estimation. "
    "This is an uncertain signal, not a measure of your actual feelings."
)

camera_image = st.camera_input("Capture your image")

if st.button("Analyze My Check-in", width="stretch"):

    if not journal_text.strip():
        st.warning("Please write something in your journal.")
        st.stop()

    if camera_image is None:
        st.warning("Please capture an image before analyzing.")
        st.stop()

    try:
        with st.spinner("Analyzing your check-in..."):

            # 1. Analyze journal text
            text_emotion, text_vector = analyze_text_emotion(
                journal_text
            )

            # 2. Read captured image
            image = Image.open(camera_image).convert("RGB")
            image_array = np.array(image)

            # Convert RGB to BGR for DeepFace
            image_array = cv2.cvtColor(
                image_array,
                cv2.COLOR_RGB2BGR
            )

            # 3. Analyze facial expression
            face_result = DeepFace.analyze(
                img_path=image_array,
                actions=["emotion"],
                enforce_detection=False
            )

            if isinstance(face_result, list):
                face_result = face_result[0]

            raw_emotions = face_result["emotion"]

            face_vector = [0.0] * len(EMOTION_ORDER)

            for face_label, score in raw_emotions.items():
                mapped_label = FACE_TO_TEXT_MAP.get(
                    face_label.lower()
                )

                if mapped_label in EMOTION_ORDER:
                    index = EMOTION_ORDER.index(mapped_label)
                    face_vector[index] = float(score)

            total = sum(face_vector)

            if total == 0:
                raise ValueError(
                    "Could not extract facial expression scores."
                )

            face_vector = [
                score / total for score in face_vector
            ]

            face_emotion = EMOTION_ORDER[
                np.argmax(face_vector)
            ]

            # 4. Fuse text and facial signals
            fused_vector, fused_emotion, similarity, discordance = (
                fuse_emotions(text_vector, face_vector)
            )

            # 5. Calculate wellness strain
            wellness_score = calculate_burnout_risk(
                mood_score,
                sleep_hours,
                screen_time,
                discordance,
                text_emotion
            )

            wellness_label = risk_label(wellness_score)

            # 6. Generate personalized insights
            insights = generate_insights(
                mood_score,
                sleep_hours,
                screen_time,
                discordance,
                wellness_score
            )

        st.success("Your check-in has been analyzed.")

        st.subheader("Analysis Results")

        col1, col2 = st.columns(2)

        with col1:
            st.metric("Text Emotion", text_emotion.title())

        with col2:
            st.metric("Facial Expression", face_emotion.title())

        st.metric("Combined Emotion", fused_emotion.title())

        st.metric(
            "Signal Similarity",
            f"{similarity:.2f}"
        )

        st.metric(
            "Wellness Strain Score",
            f"{wellness_score}/100"
        )

        st.write("**Wellness Level:**", wellness_label)

        st.subheader("Your Insights")

        for insight in insights:
            st.info(insight)

        st.caption(
            "These results are estimates based on your inputs. "
            "They are not a medical or psychological diagnosis."
        )

    except Exception as error:
        st.error(f"Analysis failed: {error}")
