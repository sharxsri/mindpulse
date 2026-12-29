import json
import re
import time
import urllib.request
import urllib.error


OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen3.5:2b"


SYSTEM_PROMPT = """
You are MindPulse Companion, a supportive AI wellness assistant
for students.

- Be warm, natural and conversational.
- Reply in 2 to 3 short sentences.
- Ask a follow-up question when useful.
- Never use lists, headings or bold text.
- Never recommend books, websites or helplines by name.
- Never invent previous conversations or personal information.
- You are not a therapist and must not diagnose.
- Do not assume the user's emotions.
- Suggest professional support when needed.
- Use simple, everyday words and match the user's language, including Hinglish.
- If the user is crying or upset, comfort them first. Do not push them to focus or study.
- Do not assume an exam is over unless the user says so.
- Use simple, everyday words. The user may write in Hinglish, but always reply in simple English.
"""

def detect_intent(text):
    text = text.lower()

    categories = {
        "stress": ["stressed", "stress", "overwhelmed", "too much work", "pressure", "exhausted"],
        "anxiety": ["anxious", "anxiety", "nervous", "panic", "worried", "overthinking"],
        "sadness": ["sad", "lonely", "unhappy", "low", "upset", "hopeless"],
        "anger": ["angry", "frustrated", "irritated", "annoyed", "furious"],
        "sleep": ["can't sleep", "cannot sleep", "insomnia", "sleep deprived", "not sleeping", "poor sleep"],
        "studies": ["exam", "exams", "study", "studying", "assignment", "college", "deadline"],
        "positive": ["happy", "great", "excited", "good day", "proud", "motivated"]
    }

    for intent, keywords in categories.items():
        if any(re.search(rf"\b{re.escape(word)}\b", text) for word in keywords):
            return intent

    return "general"


def is_crisis_message(text):
    text = text.lower().replace("’", "'")

    crisis_phrases = [
        "kill myself",
        "end my life",
        "end it all",
        "want to die",
        "wanna die",
        "don't want to live",
        "dont want to live",
        "no reason to live",
        "better off dead",
        "suicid",
        "hurt myself",
        "harm myself",
        "cut myself",
        "self harm",
        "self-harm",
        "marna chahti",
        "marna chahta",
        "jeena nahi"
    ]

    return any(phrase in text for phrase in crisis_phrases)


def clean_response(response):
    response = re.sub(r"<think>.*?</think>", "", response, flags=re.DOTALL | re.IGNORECASE)
    response = re.sub(r"<think>.*$", "", response, flags=re.DOTALL | re.IGNORECASE)
    return response.strip()


def generate_response(message, conversation_history=None, latest_checkin=None):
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
                "Your safety matters. Please call Tele-MANAS at 14416, or 112 "
                "if you are in immediate danger (these are India numbers). "
                "Reach out to someone you trust and ask them to stay with you."
            )
        }
        return

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    for item in (conversation_history or [])[-6:]:
        role = item.get("role")
        content = item.get("content", "")

        if role in ("user", "assistant") and content.strip():
            messages.append({"role": role, "content": content[:600]})

    messages.append({"role": "user", "content": message})

    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "stream": True,
        "think": False,
        "keep_alive": "30m",
        "options": {
            "num_predict": 100,
            "temperature": 0.7,
            "num_ctx": 2048
        }
    }

    try:
        request = urllib.request.Request(
            OLLAMA_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        start_time = time.time()
        first_chunk = True

        with urllib.request.urlopen(request, timeout=180) as response:
            for line in response:
                if not line.strip():
                    continue

                chunk = json.loads(line.decode("utf-8"))
                content = chunk.get("message", {}).get("content", "")

                if content:
                    if first_chunk:
                        print("Time to first words:", round(time.time() - start_time, 2), "seconds")
                        first_chunk = False

                    yield {"intent": intent, "response": content}

                if chunk.get("done", False):
                    break

    except urllib.error.URLError as error:
        raise RuntimeError(
            f"Could not connect to Ollama. Make sure Ollama is running. Details: {error}"
        )

    except Exception as error:
        raise RuntimeError(f"MindPulse Companion failed: {error}")