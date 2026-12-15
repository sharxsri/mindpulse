import cv2
from deepface import DeepFace

cap = cv2.VideoCapture(0)

print("Opening webcam... Press SPACE to capture, or Q to quit.")

while True:
    ret, frame = cap.read()

    if not ret:
        print("Could not access webcam.")
        break

    cv2.imshow("MindPulse Face Emotion Capture", frame)

    key = cv2.waitKey(1)

    if key == ord(" "):
        print("Analyzing emotion...")

        try:
            result = DeepFace.analyze(
                frame,
                actions=["emotion"],
                enforce_detection=False
            )

            emotion_data = result[0]["emotion"]
            dominant_emotion = result[0]["dominant_emotion"]

            print("\nFacial Emotion Analysis:")
            print("Dominant emotion:", dominant_emotion)

            for emotion, score in emotion_data.items():
                print(f"{emotion}: {score:.2f}")

        except Exception as e:
            print("Error analyzing face:", e)

    elif key == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()