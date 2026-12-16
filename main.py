
from transformers import pipeline
from deepface import DeepFace
from sklearn.metrics.pairwise import cosine_similarity
import cv2
import numpy as np

from database import create_table, save_log
from burnout_engine import calculate_burnout_risk, risk_label
from insights import generate_insights

EMOTION_ORDER = [
    "joy", "sadness", "anger", "fear",
    "surprise", "disgust", "neutral"
]

FACE_TO_TEXT_MAP = {
    "happy": "joy",
    "sad": "sadness",
    "angry": "anger",
    "fear": "fear",
    "surprise": "surprise",
    "disgust": "disgust",
    "neutral": "neutral"
}

def analyze_text_emotion(journal_text):
    classifier = pipeline(
        "text-classification",
        model="j-hartmann/emotion-english-distilroberta-base",
        top_k=None
    )

    results = classifier(journal_text)[0]

    emotion_dict = {
        item["label"]: item["score"]
        for item in results
    }

    vector = [
        emotion_dict.get(emotion, 0)
        for emotion in EMOTION_ORDER
    ]

    dominant_emotion = max(
        emotion_dict,
        key=emotion_dict.get
    )

    return dominant_emotion, vector

def analyze_face_emotion():
    cap = cv2.VideoCapture(0)

    print("Opening webcam...")
    print("Press SPACE to capture your face.")
    print("Press Q to quit.")

    face_vector = None
    dominant_face_emotion = None

    try:
        while True:
            ret, frame = cap.read()

            if not ret:
                print("Could not access webcam.")
                break

            cv2.imshow("MindPulse Face Capture", frame)

            key = cv2.waitKey(1)

            if key == ord(" "):
                print("Analyzing face...")

                result = DeepFace.analyze(
                    frame,
                    actions=["emotion"],
                    enforce_detection=False
                )

                emotion_data = result[0]["emotion"]
                dominant_raw = result[0]["dominant_emotion"]

                converted = {}

                for face_emotion, score in emotion_data.items():
                    mapped = FACE_TO_TEXT_MAP.get(face_emotion)

                    if mapped:
                        converted[mapped] = score / 100

                face_vector = [
                    converted.get(emotion, 0)
                    for emotion in EMOTION_ORDER
                ]

                dominant_face_emotion = FACE_TO_TEXT_MAP.get(
                    dominant_raw,
                    dominant_raw
                )

                break

            elif key == ord("q"):
                break

    finally:
        cap.release()
        cv2.destroyAllWindows()

    return dominant_face_emotion, face_vector

def calculate_discordance(text_vector, face_vector):
    text_array = np.array([text_vector])
    face_array = np.array([face_vector])

    similarity = cosine_similarity(
        text_array,
        face_array
    )[0][0]

    discordance = 1 - similarity

    return round(float(discordance), 3)

def main():
    create_table()

    print("\nWelcome to MindPulse Check-In\n")

    journal_text = input("Write your journal entry: ")

    if not journal_text.strip():
        print("Journal entry cannot be empty.")
        return

    mood_score = int(input("Mood score today (1-10): "))
    sleep_hours = float(input("Sleep hours last night: "))
    screen_time = float(input("Screen time today in hours: "))

    print("\nAnalyzing journal text...")

    dominant_text_emotion, text_vector = analyze_text_emotion(
        journal_text
    )

    print("Text emotion:", dominant_text_emotion)

    print("\nNow capturing facial emotion...")

    dominant_face_emotion, face_vector = analyze_face_emotion()

    if face_vector is None:
        print("Face capture cancelled.")
        return

    print("Face emotion:", dominant_face_emotion)

    discordance_score = calculate_discordance(
        text_vector,
        face_vector
    )

    print("\nDiscordance score:", discordance_score)

    wellness_score = calculate_burnout_risk(
        mood_score=mood_score,
        sleep_hours=sleep_hours,
        screen_time=screen_time,
        discordance_score=discordance_score,
        text_emotion=dominant_text_emotion
    )

    wellness_label = risk_label(wellness_score)

    print("\nWellness Strain Score:", wellness_score)
    print("Wellness Level:", wellness_label)
        # Generate personalized insights
    personalized_insights = generate_insights(
        mood=mood_score,
        sleep=sleep_hours,
        screen_time=screen_time,
        discordance=discordance_score,
        burnout_score=wellness_score
    )

    print("\nPersonalized Insights:")

    for insight in personalized_insights:
        print("-", insight)

    if discordance_score > 0.5:
        print("Insight: Your written and facial signals differ.")
    else:
        print("Insight: Your written and facial signals appear similar.")

    save_log(
        journal_text=journal_text,
        text_emotion=dominant_text_emotion,
        face_emotion=dominant_face_emotion,
        mood_score=mood_score,
        sleep_hours=sleep_hours,
        screen_time=screen_time,
        discordance_score=discordance_score,
        wellness_score=wellness_score,
        wellness_label=wellness_label
    )

    print("\nCheck-in saved successfully.")


if __name__ == "__main__":
    main()

# Personalized Insights
st.subheader("Personalized Insights")

latest = df.sort_values("timestamp").iloc[-1]

dashboard_insights = generate_insights(
    mood=latest["mood_score"],
    sleep=latest["sleep_hours"],
    screen_time=latest["screen_time"],
    discordance=latest["discordance_score"],
    burnout_score=latest["wellness_score"]
)

for insight in dashboard_insights:
    st.info(insight)