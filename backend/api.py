
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from transformers import pipeline
from deepface import DeepFace

import cv2
import numpy as np

from database import create_table, save_checkin_log, get_logs
from fusion import fuse_emotions
from burnout_engine import calculate_burnout_risk, risk_label
from backend.companion import generate_response
from fastapi.responses import StreamingResponse
import json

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

MODEL_NAME = "j-hartmann/emotion-english-distilroberta-base"

text_classifier = None

create_table()


def get_text_classifier():
    global text_classifier

    if text_classifier is None:
        text_classifier = pipeline(
            "text-classification",
            model=MODEL_NAME,
            top_k=None
        )

    return text_classifier


def analyze_text(journal_text):
    classifier = get_text_classifier()
    results = classifier(journal_text)[0]

    emotion_dict = {
        item["label"].lower(): float(item["score"])
        for item in results
    }

    emotion_scores = {
        emotion: emotion_dict.get(emotion, 0.0)
        for emotion in EMOTION_ORDER
    }

    dominant = max(emotion_scores, key=emotion_scores.get)

    vector = [
        emotion_scores[emotion]
        for emotion in EMOTION_ORDER
    ]

    return dominant, vector, emotion_scores


def analyze_face_image(image):
    result = DeepFace.analyze(
        img_path=image,
        actions=["emotion"],
        enforce_detection=True
    )

    if isinstance(result, list):
        if not result:
            raise ValueError("No face detected.")
        result = result[0]

    raw_emotions = result["emotion"]
    face_vector = [0.0] * len(EMOTION_ORDER)

    for label, score in raw_emotions.items():
        mapped = FACE_TO_TEXT_MAP.get(label.lower())

        if mapped in EMOTION_ORDER:
            index = EMOTION_ORDER.index(mapped)
            face_vector[index] = float(score)

    total = sum(face_vector)

    if total <= 0:
        raise ValueError("No valid facial emotion scores found.")

    face_vector = [score / total for score in face_vector]

    dominant = EMOTION_ORDER[int(np.argmax(face_vector))]

    return dominant, face_vector

def aggregate_facial_samples(samples):
    """
    Aggregate emotion scores collected throughout a journaling session.
    """

    if not isinstance(samples, list) or not samples:
        raise ValueError("No facial samples provided.")

    valid_vectors = []

    for sample in samples:
        scores = sample.get("emotion_scores", {})

        vector = [
            float(scores.get(emotion, 0.0))
            for emotion in EMOTION_ORDER
        ]

        if not np.all(np.isfinite(vector)):
            continue

        if any(score < 0 for score in vector):
            continue

        total = sum(vector)

        if total <= 0:
            continue

        vector = [score / total for score in vector]
        valid_vectors.append(vector)

    if not valid_vectors:
        raise ValueError("No valid facial emotion samples found.")

    average_vector = np.mean(valid_vectors, axis=0)
    average_vector = average_vector / average_vector.sum()

    dominant = EMOTION_ORDER[int(np.argmax(average_vector))]

    return dominant, average_vector.tolist()


app = FastAPI(
    title="MindPulse API",
    description="Backend for MindPulse",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class JournalRequest(BaseModel):
    journal_text: str

class ChatMessage(BaseModel):
    role: str
    content: str


class CompanionRequest(BaseModel):
    message: str
    conversation_history: list[ChatMessage] = []

@app.get("/")
def home():
    return {
        "message": "MindPulse API is running",
        "status": "healthy"
    }


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/analyze-text")
def analyze_text_endpoint(request: JournalRequest):
    journal_text = request.journal_text.strip()

    if not journal_text:
        raise HTTPException(
            status_code=400,
            detail="Journal entry cannot be empty."
        )

    try:
        dominant, vector, scores = analyze_text(journal_text)

        return {
            "text_emotion": dominant,
            "emotion_scores": scores
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Text analysis failed: {str(error)}"
        )


@app.post("/analyze-face")
async def analyze_face_endpoint(file: UploadFile = File(...)):
    if file.content_type not in ["image/jpeg", "image/png"]:
        raise HTTPException(
            status_code=400,
            detail="Please upload a JPEG or PNG image."
        )

    image_bytes = await file.read()

    if not image_bytes:
        raise HTTPException(
            status_code=400,
            detail="Uploaded image is empty."
        )

    image_array = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

    if image is None:
        raise HTTPException(
            status_code=400,
            detail="Could not read uploaded image."
        )

    try:
        dominant, vector = analyze_face_image(image)

        return {
            "face_emotion": dominant,
            "emotion_scores": dict(zip(EMOTION_ORDER, vector))
        }

    except Exception as error:
        raise HTTPException(
            status_code=422,
            detail=f"Facial analysis failed: {str(error)}"
        )


@app.post("/complete-checkin")
async def complete_checkin(
    journal_text: str = Form(...),
    mood_score: int = Form(..., ge=1, le=10),
    sleep_hours: float = Form(..., ge=0, le=24),
    screen_time: float = Form(..., ge=0, le=24),
    facial_samples: str = Form(None),
    file: UploadFile = File(None)
):
    journal_text = journal_text.strip()

    if not journal_text:
        raise HTTPException(
            status_code=400,
            detail="Journal entry cannot be empty."
        )

    try:
        # 1. Analyse journal text
        text_emotion, text_vector, text_scores = analyze_text(
            journal_text
        )

        # 2. Read facial samples collected during journaling
        samples = []

        if facial_samples:
            try:
                samples = json.loads(facial_samples)
            except json.JSONDecodeError:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid facial samples format."
                )

            if not isinstance(samples, list):
                raise HTTPException(
                    status_code=400,
                    detail="Facial samples must be a list."
                )

            if not all(isinstance(sample, dict) for sample in samples):
                raise HTTPException(
                    status_code=400,
                    detail="Invalid facial sample data."
                )

        face_emotion = None
        face_vector = None

        # 3. Aggregate facial emotion scores across the session
        if samples:
            try:
                face_emotion, face_vector = aggregate_facial_samples(
                    samples
                )
            except (ValueError, TypeError, KeyError) as error:
                raise HTTPException(
                    status_code=422,
                    detail=f"Facial sample processing failed: {str(error)}"
                )

        # 4. Support the previous single-image method as a fallback
        elif file is not None:
            if file.content_type not in ["image/jpeg", "image/png"]:
                raise HTTPException(
                    status_code=400,
                    detail="Please upload a JPEG or PNG image."
                )

            image_bytes = await file.read()

            if not image_bytes:
                raise HTTPException(
                    status_code=400,
                    detail="Uploaded image is empty."
                )

            image_array = np.frombuffer(image_bytes, np.uint8)
            image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

            if image is None:
                raise HTTPException(
                    status_code=400,
                    detail="Could not read uploaded image."
                )

            face_emotion, face_vector = analyze_face_image(image)

        # 5. Fuse text and facial emotions when facial data exists
        if face_vector is not None:
            (
                fused_vector,
                fused_emotion,
                similarity,
                discordance
            ) = fuse_emotions(text_vector, face_vector)

        else:
            fused_vector = text_vector
            fused_emotion = text_emotion
            similarity = None
            discordance = None

        # 6. Calculate wellness strain
        wellness_score = calculate_burnout_risk(
            mood_score=mood_score,
            sleep_hours=sleep_hours,
            screen_time=screen_time,
            discordance_score=(
                discordance if discordance is not None else 0
            ),
            text_emotion=text_emotion
        )

        wellness_label = risk_label(wellness_score)

        # 7. Save the complete check-in and facial samples
        save_checkin_log(
            journal_text=journal_text,
            text_emotion=text_emotion,
            face_emotion=face_emotion,
            fused_emotion=fused_emotion,
            text_vector=text_vector,
            face_vector=face_vector,
            fused_vector=fused_vector,
            similarity_score=similarity,
            mood_score=mood_score,
            sleep_hours=sleep_hours,
            screen_time=screen_time,
            discordance_score=discordance,
            wellness_score=wellness_score,
            wellness_label=wellness_label,
            facial_samples=samples if samples else None
        )

        # 8. Return check-in results
        return {
            "saved": True,
            "text_emotion": text_emotion,
            "face_emotion": face_emotion,
            "fused_emotion": fused_emotion,
            "similarity_score": similarity,
            "discordance_score": discordance,
            "wellness_score": wellness_score,
            "wellness_label": wellness_label,
            "facial_sample_count": len(samples),
            "emotion_scores": dict(
                zip(EMOTION_ORDER, fused_vector)
            )
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Check-in failed: {str(error)}"
        )
    

@app.get("/checkins")
async def get_checkin_history():
    try:
        logs = get_logs()
        return {"checkins": logs}

    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))


@app.post("/companion")
async def companion_endpoint(request: CompanionRequest):
    message = request.message.strip()

    if not message:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty."
        )

    if len(message) > 2000:
        raise HTTPException(
            status_code=400,
            detail="Message is too long."
        )

    history = [
        {
            "role": item.role,
            "content": item.content
        }
        for item in request.conversation_history[-4:]
        if item.role in ["user", "assistant"]
    ]

    def stream_companion():
        try:
            for chunk in generate_response(
                message,
                conversation_history=history
            ):
                yield json.dumps(chunk) + "\n"

        except Exception as error:
            yield json.dumps({
                "error": str(error)
            }) + "\n"

    return StreamingResponse(
        stream_companion(),
        media_type="application/x-ndjson"
    )
