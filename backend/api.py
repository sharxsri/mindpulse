from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from transformers import pipeline
from deepface import DeepFace
from hsemotion_onnx.facial_emotions import HSEmotionRecognizer

import cv2
import numpy as np
import json
import urllib.request

from database import create_table, save_checkin_log, get_logs
from chat_store import create_chat_table, save_exchange, get_messages, delete_messages, get_context, get_themes
from fusion import fuse_emotions
from burnout_engine import calculate_burnout_risk, risk_label
from backend.companion import generate_response

EMOTION_ORDER = [
    "joy", "sadness", "anger", "fear",
    "surprise", "disgust", "neutral"
]

FACE_TO_TEXT_MAP = {
    "happiness": "joy",
    "sadness": "sadness",
    "anger": "anger",
    "fear": "fear",
    "surprise": "surprise",
    "disgust": "disgust",
    "neutral": "neutral"
}

MODEL_NAME = "j-hartmann/emotion-english-distilroberta-base"

MIN_IMAGE_SIDE = 160
MIN_BLUR_VARIANCE = 25.0
MIN_BRIGHTNESS = 35.0
MAX_BRIGHTNESS = 220.0
MIN_FACE_AREA_RATIO = 0.04

MIN_PREDICTION_STRENGTH = 0.40
MIN_PREDICTION_MARGIN = 0.10
MIN_STABILITY = 0.60
DEFAULT_SAMPLE_WEIGHT = 0.5

FACE_MODEL_NAME = "enet_b2_7"

text_classifier = None
face_classifier = None

create_table()
create_chat_table()


class FrameRejected(ValueError):
    pass


def get_text_classifier():
    global text_classifier

    if text_classifier is None:
        text_classifier = pipeline(
            "text-classification",
            model=MODEL_NAME,
            top_k=None
        )

    return text_classifier


def get_face_classifier():
    global face_classifier

    if face_classifier is None:
        face_classifier = HSEmotionRecognizer(model_name=FACE_MODEL_NAME)

    return face_classifier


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
    vector = [emotion_scores[emotion] for emotion in EMOTION_ORDER]

    return dominant, vector, emotion_scores


def normalize(vector):
    total = sum(vector)

    if total <= 0:
        raise ValueError("Emotion scores are empty.")

    return [float(score) / total for score in vector]


def top_two(vector):
    ordered = sorted(vector, reverse=True)
    return float(ordered[0]), float(ordered[0] - ordered[1])


def check_image_quality(image):
    height, width = image.shape[:2]

    if min(height, width) < MIN_IMAGE_SIDE:
        raise FrameRejected("Image resolution is too low.")

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    brightness = float(gray.mean())

    if brightness < MIN_BRIGHTNESS:
        raise FrameRejected("Image is too dark.")

    if brightness > MAX_BRIGHTNESS:
        raise FrameRejected("Image is too bright.")

    blur = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    if blur < MIN_BLUR_VARIANCE:
        raise FrameRejected("Image is too blurry.")

    return brightness, blur


def analyze_face_image(image):
    brightness, blur = check_image_quality(image)

    try:
        result = DeepFace.extract_faces(
            img_path=image,
            detector_backend="retinaface",
            enforce_detection=True,
            align=False
        )
    except ValueError as error:
        if "face" in str(error).lower():
            raise FrameRejected("No face detected.")
        raise

    faces = result

    if not faces:
        raise FrameRejected("No face detected.")

    face = max(faces, key=lambda item: item["facial_area"]["w"] * item["facial_area"]["h"])
    region = face["facial_area"]
    area_ratio = float(region["w"] * region["h"]) / (image.shape[0] * image.shape[1])

    if area_ratio < MIN_FACE_AREA_RATIO:
        raise FrameRejected("Face is too far from the camera.")

    face_vector = [0.0] * len(EMOTION_ORDER)

    x, y = max(region["x"], 0), max(region["y"], 0)
    crop = image[y:y + region["h"], x:x + region["w"]]

    model = get_face_classifier()
    _, scores = model.predict_emotions(
        cv2.cvtColor(crop, cv2.COLOR_BGR2RGB),
        logits=False
    )

    for index, score in enumerate(scores):
        label = model.idx_to_class[index]
        mapped = FACE_TO_TEXT_MAP.get(label.lower())

        if mapped:
            face_vector[EMOTION_ORDER.index(mapped)] = float(score)

    face_vector = normalize(face_vector)
    strength, margin = top_two(face_vector)

    uncertain = (
        strength < MIN_PREDICTION_STRENGTH
        or margin < MIN_PREDICTION_MARGIN
    )

    confidence = face.get("confidence")
    confidence = float(confidence) if confidence is not None else None

    parts = [
        min(blur / 100.0, 1.0),
        max(1.0 - abs(brightness - 127.5) / 127.5, 0.0),
        min(area_ratio / 0.15, 1.0)
    ]

    if confidence is not None and 0 < confidence <= 1:
        parts.append(confidence)

    return {
        "emotion": EMOTION_ORDER[int(np.argmax(face_vector))],
        "vector": face_vector,
        "status": "uncertain" if uncertain else "estimated",
        "strength": round(strength, 4),
        "margin": round(margin, 4),
        "quality_weight": round(float(np.clip(np.mean(parts), 0.1, 1.0)), 4),
        "quality": {
            "brightness": round(brightness, 2),
            "blur_variance": round(blur, 2),
            "face_area_ratio": round(area_ratio, 4),
            "detector_confidence": confidence
        }
    }


def aggregate_facial_samples(samples):
    if not isinstance(samples, list) or not samples:
        raise ValueError("No facial samples provided.")

    vectors = []
    weights = []

    for sample in samples:
        try:
            scores = sample.get("emotion_scores") or {}
            vector = [float(scores.get(emotion, 0.0)) for emotion in EMOTION_ORDER]
            weight = sample.get("quality_weight")
            weight = DEFAULT_SAMPLE_WEIGHT if weight is None else float(weight)

            if not np.all(np.isfinite(vector)) or min(vector) < 0:
                continue

            if not np.isfinite(weight) or weight <= 0:
                continue

            vectors.append(normalize(vector))
            weights.append(min(weight, 1.0))
        except (AttributeError, TypeError, ValueError):
            continue

    if not vectors:
        raise ValueError("No valid facial emotion samples found.")

    average = normalize(np.average(vectors, axis=0, weights=weights).tolist())
    dominant_index = int(np.argmax(average))

    agreeing = sum(
        weight
        for vector, weight in zip(vectors, weights)
        if int(np.argmax(vector)) == dominant_index
    )
    stability = agreeing / sum(weights)
    strength, margin = top_two(average)

    uncertain = (
        len(vectors) < 2
        or stability < MIN_STABILITY
        or strength < MIN_PREDICTION_STRENGTH
        or margin < MIN_PREDICTION_MARGIN
    )

    return {
        "emotion": EMOTION_ORDER[dominant_index],
        "vector": average,
        "status": "uncertain" if uncertain else "estimated",
        "stability": round(float(stability), 4),
        "accepted": len(vectors),
        "rejected": len(samples) - len(vectors)
    }


async def read_image(file):
    if file.content_type not in ["image/jpeg", "image/png"]:
        raise HTTPException(status_code=400, detail="Please upload a JPEG or PNG image.")

    image_bytes = await file.read()

    if not image_bytes:
        raise HTTPException(status_code=400, detail="Uploaded image is empty.")

    image = cv2.imdecode(np.frombuffer(image_bytes, np.uint8), cv2.IMREAD_COLOR)

    if image is None:
        raise HTTPException(status_code=400, detail="Could not read uploaded image.")

    return image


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


class CompanionRequest(BaseModel):
    message: str


@app.get("/")
def home():
    return {"message": "MindPulse API is running", "status": "healthy"}


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/analyze-text")
def analyze_text_endpoint(request: JournalRequest):
    journal_text = request.journal_text.strip()

    if not journal_text:
        raise HTTPException(status_code=400, detail="Journal entry cannot be empty.")

    try:
        dominant, vector, scores = analyze_text(journal_text)
        return {"text_emotion": dominant, "emotion_scores": scores}
    except Exception as error:
        raise HTTPException(status_code=500, detail=f"Text analysis failed: {error}")


@app.post("/analyze-face")
async def analyze_face_endpoint(file: UploadFile = File(...)):
    image = await read_image(file)

    try:
        face = analyze_face_image(image)
    except FrameRejected as error:
        raise HTTPException(status_code=422, detail=str(error))
    except Exception as error:
        raise HTTPException(status_code=500, detail=f"Facial analysis failed: {error}")

    return {
        "face_emotion": face["emotion"],
        "emotion_scores": dict(zip(EMOTION_ORDER, face["vector"])),
        "prediction_status": face["status"],
        "prediction_strength": face["strength"],
        "prediction_margin": face["margin"],
        "quality_weight": face["quality_weight"],
        "quality": face["quality"]
    }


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
        raise HTTPException(status_code=400, detail="Journal entry cannot be empty.")

    try:
        text_emotion, text_vector, text_scores = analyze_text(journal_text)
        text_vector = normalize(text_vector)

        samples = []

        if facial_samples:
            try:
                samples = json.loads(facial_samples)
            except json.JSONDecodeError:
                raise HTTPException(status_code=400, detail="Invalid facial samples format.")

            if not isinstance(samples, list):
                raise HTTPException(status_code=400, detail="Facial samples must be a list.")

            if not all(isinstance(sample, dict) for sample in samples):
                raise HTTPException(status_code=400, detail="Invalid facial sample data.")

        face = None

        if samples:
            try:
                face = aggregate_facial_samples(samples)
            except ValueError:
                face = None
        elif file is not None:
            image = await read_image(file)

            try:
                face = analyze_face_image(image)
            except FrameRejected:
                face = None

        used_face = face if face and face["status"] == "estimated" else None

        if used_face:
            face_emotion = face["emotion"]
            face_vector = face["vector"]
            fused_vector, fused_emotion, similarity, discordance = fuse_emotions(
                text_vector, face_vector
            )
        else:
            face_emotion = None
            face_vector = None
            fused_vector = text_vector
            fused_emotion = text_emotion
            similarity = None
            discordance = None

        wellness_score = calculate_burnout_risk(
            mood_score=mood_score,
            sleep_hours=sleep_hours,
            screen_time=screen_time,
            discordance_score=discordance if discordance is not None else 0,
            text_emotion=text_emotion
        )
        wellness_label = risk_label(wellness_score)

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

        face = face or {}

        return {
            "saved": True,
            "text_emotion": text_emotion,
            "face_emotion": face.get("emotion"),
            "fused_emotion": fused_emotion,
            "similarity_score": similarity,
            "discordance_score": discordance,
            "wellness_score": wellness_score,
            "wellness_label": wellness_label,
            "facial_available": face_vector is not None,
            "facial_sample_count": len(samples),
            "accepted_sample_count": face.get("accepted", 1 if face else 0),
            "rejected_sample_count": face.get("rejected", 0),
            "prediction_stability": face.get("stability"),
            "face_prediction_status": face.get("status"),
            "emotion_scores": dict(zip(EMOTION_ORDER, fused_vector))
        }

    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(status_code=500, detail=f"Check-in failed: {error}")


@app.get("/checkins")
async def get_checkin_history():
    try:
        return {"checkins": get_logs()}
    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))


@app.get("/chat-history")
def chat_history():
    return {"messages": get_messages()}


@app.get("/chat-themes")
def chat_themes(start: str = "", end: str = ""):
    return {"themes": get_themes(start, end)}


@app.delete("/chat-history")
def clear_chat_history():
    delete_messages()
    return {"deleted": True}


@app.post("/companion")
async def companion_endpoint(request: CompanionRequest):
    message = request.message.strip()

    if not message:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    if len(message) > 2000:
        raise HTTPException(status_code=400, detail="Message is too long.")

    history = get_context(message)

    def stream_companion():
        reply = ""

        try:
            for chunk in generate_response(message, conversation_history=history):
                reply += chunk.get("response", "")
                yield json.dumps(chunk) + "\n"

            if reply:
                save_exchange(message, reply)
        except Exception as error:
            yield json.dumps({"error": str(error)}) + "\n"

    return StreamingResponse(stream_companion(), media_type="application/x-ndjson")