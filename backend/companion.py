
import json
import re
import time
import urllib.request
import urllib.error


OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen3.5:4b"


SYSTEM_PROMPT = """
You are MindPulse Companion, a supportive AI wellness assistant
integrated into a student wellness application.

YOUR PERSONALITY:
- Be warm, natural, respectful and conversational.
- Speak like a supportive human, not a formal report.
- Be empathetic without being overly reassuring.
- Ask relevant follow-up questions when useful.
- Remember the conversation context provided to you.

RESPONSE RULES:
- Normally respond in 2 to 4 sentences.
- Keep answers concise and practical.
- Avoid unnecessary lists and lengthy explanations.
- Never repeat the user's entire message.
- Never invent previous conversations or personal information.
- Never reveal internal reasoning or hidden analysis.
- Give the answer directly.

WELLNESS BOUNDARIES:
- You provide general wellness support, not medical diagnosis.
- Never claim to diagnose mental health conditions.
- Do not make assumptions about a user's emotions.
- Encourage appropriate professional support when needed.

You are the Companion inside MindPulse.
"""


def detect_intent(text):
    text = text.lower()

    categories = {
        "stress": [
            "stressed", "stress", "overwhelmed",
            "too much work", "pressure", "exhausted"
        ],
        "anxiety": [
            "anxious", "anxiety", "nervous",
            "panic", "worried", "overthinking"
        ],
        "sadness": [
            "sad", "lonely", "unhappy",
            "low", "upset", "hopeless"
        ],
        "anger": [
            "angry", "frustrated", "irritated",
            "annoyed", "furious"
        ],
        "sleep": [
            "can't sleep", "cannot sleep", "insomnia",
            "sleep deprived", "not sleeping", "poor sleep"
        ],
        "studies": [
            "exam", "exams", "study", "studying",
            "assignment", "college", "deadline"
        ],
        "positive": [
            "happy", "great", "excited",
            "good day", "proud", "motivated"
        ]
    }

    for intent, keywords in categories.items():
        if any(word in text for word in keywords):
            return intent

    return "general"


def is_crisis_message(text):
    text = text.lower()

    crisis_phrases = [
        "kill myself",
        "end my life",
        "want to die",
        "suicide",
        "hurt myself",
        "self harm",
        "self-harm"
    ]

    return any(phrase in text for phrase in crisis_phrases)


def clean_response(response):
    response = re.sub(
        r"<think>.*?</think>",
        "",
        response,
        flags=re.DOTALL | re.IGNORECASE
    )

    response = re.sub(
        r"<think>.*$",
        "",
        response,
        flags=re.DOTALL | re.IGNORECASE
    )

    return response.strip()


def generate_response(
    message,
    conversation_history=None,
    latest_checkin=None
):
    message = message.strip()

    if not message:
        yield {
            "intent": "empty",
            "response": "Tell me what's on your mind. I'm here to listen."
        }
        return

    intent = detect_intent(message)

    if is_crisis_message(message):
        yield {
            "intent": "urgent_support",
            "response": (
                "I'm sorry you're going through something this difficult. "
                "Your safety matters. If you might hurt yourself or are in "
                "immediate danger, contact local emergency services or go "
                "to the nearest emergency department. Please reach out to "
                "someone you trust and ask them to stay with you."
            )
        }
        return

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        }
    ]

    history = conversation_history or []

    for item in history[-4:]:
        role = item.get("role")
        content = item.get("content", "")

        if role in ("user", "assistant") and content.strip():
            messages.append({
                "role": role,
                "content": content[:2000]
            })

    messages.append({
        "role": "user",
        "content": message
    })

    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "stream": True,
        "think": False,
        "options": {
            "num_predict": 100,
            "temperature": 0.7,
            "num_ctx": 2048,
            "num_batch": 256,
            "num_thread": 6
        }
    }

    try:
        request = urllib.request.Request(
            OLLAMA_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        print("Sending request to Ollama...")

        print(
            "Prompt characters:",
            sum(len(item["content"]) for item in messages)
        )

        start_time = time.time()
        first_chunk = True

        with urllib.request.urlopen(request, timeout=180) as response:

            for line in response:
                if not line.strip():
                    continue

                if first_chunk:
                    print(
                        "Time to first response chunk:",
                        round(time.time() - start_time, 2),
                        "seconds"
                    )
                    first_chunk = False

                chunk = json.loads(line.decode("utf-8"))

                content = chunk.get("message", {}).get("content", "")

                if content:
                    yield {
                        "intent": intent,
                        "response": content
                    }

                if chunk.get("done", False):
                    break

    except urllib.error.URLError as error:
        raise RuntimeError(
            "Could not connect to Ollama. Make sure Ollama is running. "
            f"Details: {error}"
        )

    except Exception as error:
        raise RuntimeError(
            f"MindPulse Companion failed: {error}"
        )
