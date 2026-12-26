
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

EMOTION_ORDER = [
    "joy",
    "sadness",
    "anger",
    "fear",
    "surprise",
    "disgust",
    "neutral"
]


def fuse_emotions(text_vector, face_vector, text_weight=0.6):
    """
    Combine text and facial emotion probability distributions.
    """

    text_vector = np.array(text_vector, dtype=float)
    face_vector = np.array(face_vector, dtype=float)

    if text_vector.shape != face_vector.shape:
        raise ValueError("Text and face vectors must have the same dimensions.")

    if text_vector.size != len(EMOTION_ORDER):
        raise ValueError("Expected 7 emotion values in each vector.")

    if not np.all(np.isfinite(text_vector)) or not np.all(np.isfinite(face_vector)):
        raise ValueError("Emotion vectors contain invalid values.")

    if np.any(text_vector < 0) or np.any(face_vector < 0):
        raise ValueError("Emotion probabilities cannot be negative.")

    if text_vector.sum() == 0 or face_vector.sum() == 0:
        raise ValueError("Emotion vectors cannot contain only zeros.")

    if not 0 <= text_weight <= 1:
        raise ValueError("Text weight must be between 0 and 1.")

    # Normalize both probability distributions
    text_vector = text_vector / text_vector.sum()
    face_vector = face_vector / face_vector.sum()

    # Calculate similarity and discordance
    similarity = cosine_similarity(
        text_vector.reshape(1, -1),
        face_vector.reshape(1, -1)
    )[0][0]

    discordance = 1 - similarity

    # Weighted fusion
    face_weight = 1 - text_weight

    fused_vector = (
        text_weight * text_vector
        + face_weight * face_vector
    )

    dominant_emotion = EMOTION_ORDER[np.argmax(fused_vector)]

    return (
        fused_vector.tolist(),
        dominant_emotion,
        round(float(similarity), 3),
        round(float(discordance), 3)
    )
