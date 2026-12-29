# MindPulse

A wellness journaling app that combines journal text emotion analysis, optional facial expression estimates and daily habits, with a local AI companion.

> MindPulse is a student project. It is not a medical or diagnostic tool.

## Features

- Journal emotion analysis (seven emotions)
- Optional facial expression estimates with frame quality checks and an uncertainty flag
- Text and face fusion (60:40), used only when the face result is not uncertain
- Rule-based Wellness Strain score (experimental)
- Dashboard with trends and history
- Companion chat running locally, with saved history that can be deleted
- PDF wellness report, with journal entries and chat topics off by default
- Daily reminders and an optional check-in after a difficult chat

## Screenshots

_To be added._

## Tech stack

| Part | Tools |
|---|---|
| Frontend | React, Vite, Recharts, jsPDF |
| Backend | FastAPI |
| Database | SQLite |
| Text emotion | j-hartmann/emotion-english-distilroberta-base |
| Face | RetinaFace for detection, HSEmotion (enet_b2_7) for expression |
| Companion | Ollama with a Qwen model |

## Setup

You need Python, Node.js and [Ollama](https://ollama.com).

From the project root:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
ollama pull qwen3.5:2b
uvicorn backend.api:app --reload
```

The model name is set in `backend/companion.py`. Pull the same model that is listed there.

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Wellness Strain score

Points are added and capped at 100.

| Signal | Condition | Points |
|---|---|---|
| Mood (1 to 10) | 3 or less / 5 or less / 7 or less | 25 / 15 / 8 |
| Sleep (hours) | under 5 / under 6 / under 7 | 25 / 18 / 10 |
| Screen time (hours) | over 10 / over 8 / over 6 | 20 / 12 / 6 |
| Text and face difference | over 0.7 / over 0.5 / over 0.3 | 20 / 12 / 6 |
| Journal emotion | sadness, fear, anger or disgust | 10 |

70 and above is Elevated, 40 to 69 is Moderate, below 40 is Lower. These thresholds are hand-picked and have not been clinically validated.

## Privacy

- Check-ins and chats are stored unencrypted in a local `mindpulse.db` file.
- Camera images are not saved. Facial scores, timestamps and quality details are.
- There is no login, so anyone using the same computer can see the data.

## Limitations

- Emotion models can be wrong. Their scores do not establish how a person feels.
- Accuracy has not yet been measured on a labelled dataset.
- The text model is for English.
- Reminders work only while the app is open in a browser tab.
- The check-in and crisis replies use keyword matching and can miss things. MindPulse is not a safety or crisis monitoring system.
- Companion speed and quality depend on the computer running the model.

If you are in India and need support, call Tele-MANAS at 14416. In immediate danger, call 112.