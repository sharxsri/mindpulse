
from transformers import pipeline
from deepface import DeepFace
from fusion import fuse_emotions
import cv2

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

    if not cap.isOpened():
        print("Could not access webcam.")
        cap.release()
        return None, None

    print("Opening webcam...")
    print("Press SPACE to capture your face.")
    print("Press Q to quit.")

    face_vector = None
    dominant_face_emotion = None

    try:
        while True:
            ret, frame = cap.read()

            if not ret:
                print("Could not read webcam frame.")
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
                print("Face capture cancelled.")
                break

    finally:
        cap.release()
        cv2.destroyAllWindows()

    return dominant_face_emotion, face_vector


def main():
    create_table()

    print("\nWelcome to MindPulse Check-In\n")

    # Journal input
    journal_text = input("Write your journal entry: ")

    if not journal_text.strip():
        print("Journal entry cannot be empty.")
        return

    # Behavioural inputs with validation
    try:
        mood_score = int(input("Mood score today (1-10): "))
        sleep_hours = float(input("Sleep hours last night: "))
        screen_time = float(input("Screen time today in hours: "))

        if not 1 <= mood_score <= 10:
            print("Mood score must be between 1 and 10.")
            return

        if not 0 <= sleep_hours <= 24:
            print("Sleep hours must be between 0 and 24.")
            return

        if not 0 <= screen_time <= 24:
            print("Screen time must be between 0 and 24.")
            return

    except ValueError:
        print("Please enter valid numeric values.")
        return

    # Text emotion detection
    print("\nAnalyzing journal text...")

    dominant_text_emotion, text_vector = analyze_text_emotion(
        journal_text
    )

    print("Text emotion:", dominant_text_emotion)

    # Facial emotion detection
    print("\nNow capturing facial emotion...")

    dominant_face_emotion, face_vector = analyze_face_emotion()

    if face_vector is None:
        print("Face capture unavailable. Check-in was not saved.")
        return

    print("Face emotion:", dominant_face_emotion)

    # Multimodal fusion
    fused_vector, fused_emotion, similarity_score, discordance_score = fuse_emotions(
        text_vector,
        face_vector
    )

    print("\nFusion Results:")
    print("Fused Emotion:", fused_emotion)
    print("Similarity Score:", similarity_score)
    print("Discordance Score:", discordance_score)

    # Wellness scoring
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

    # Personalized insights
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

   
    # Save check-in to database
    try:
        save_log(
            journal_text=journal_text,
            text_emotion=dominant_text_emotion,
            face_emotion=dominant_face_emotion,
            fused_emotion=fused_emotion,
            text_vector=text_vector,
            face_vector=face_vector,
            fused_vector=fused_vector,
            similarity_score=similarity_score,
            mood_score=mood_score,
            sleep_hours=sleep_hours,
            screen_time=screen_time,
            discordance_score=discordance_score,
            wellness_score=wellness_score,
            wellness_label=wellness_label
        )

        print("\nCheck-in saved successfully.")

    except Exception as error:
        print("\nCould not save check-in:", error)


    except Exception as error:
        print("\nCould not save check-in:", error)


if __name__ == "__main__":
    main()
