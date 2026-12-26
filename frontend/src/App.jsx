
import { useState, useRef, useEffect } from "react";
import {
  Heart,
  Camera,
  BookOpen,
  MessageCircle,
  LayoutDashboard,
  Send
} from "lucide-react";

import "./App.css";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer
} from "recharts";

function App() {
  const [journal, setJournal] = useState("");

  const [chatMessages, setChatMessages] = useState([]);
  const [chatInput, setChatInput] = useState("");
  const [chatLoading, setChatLoading] = useState(false);
  const [chatError, setChatError] = useState("");

  const [moodScore, setMoodScore] = useState(5);
  const [sleepHours, setSleepHours] = useState(7);
  const [screenTime, setScreenTime] = useState(5);

  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const canvasRef = useRef(null);
  const facialSamplesRef = useRef([]);
  const samplingRef = useRef(false);

  const [facialSampleCount, setFacialSampleCount] = useState(0);
  const [cameraActive, setCameraActive] = useState(false);
  const [cameraError, setCameraError] = useState("");

  const [includeFace, setIncludeFace] = useState(false);

  const [faceResult, setFaceResult] = useState(null);
  const [analysisLoading, setAnalysisLoading] = useState(false);
  const [analysisError, setAnalysisError] = useState("");

  const [textResult, setTextResult] = useState(null);
  const [textLoading, setTextLoading] = useState(false);
  const [textError, setTextError] = useState("");

  const [checkinResult, setCheckinResult] = useState(null);
  const [checkinLoading, setCheckinLoading] = useState(false);
  const [checkinError, setCheckinError] = useState("");

  const [checkinHistory, setCheckinHistory] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState("");

  async function startCamera() {
    try {
      setCameraError("");

      const stream = await navigator.mediaDevices.getUserMedia({
        video: true,
        audio: false
      });

      streamRef.current = stream;
      videoRef.current.srcObject = stream;

      await videoRef.current.play();

      setCameraActive(true);
    } catch (error) {
      setCameraError(
        "Camera access failed. Please check browser permissions."
      );
      console.error(error);
    }
  }

  function stopCamera() {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(track => track.stop());
      streamRef.current = null;
    }

    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }

    setCameraActive(false);
    setIncludeFace(false);
    facialSamplesRef.current = [];
    setFacialSampleCount(0);
  }

  async function captureCameraImage() {
    const video = videoRef.current;
    const canvas = canvasRef.current;

    if (!video || !cameraActive || !video.videoWidth) {
      throw new Error("Camera image is not ready. Try again.");
    }

    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;

    const context = canvas.getContext("2d");
    context.drawImage(video, 0, 0, canvas.width, canvas.height);

    const blob = await new Promise(resolve => {
      canvas.toBlob(resolve, "image/jpeg", 0.9);
    });

    if (!blob) {
      throw new Error("Could not capture camera image.");
    }

    return blob;
  }

  // Capture one optional facial-expression sample. Only emotion scores and
  // timestamps are retained; the camera image itself is not saved.
  async function captureFacialSample() {
    if (!cameraActive || samplingRef.current) return false;

    samplingRef.current = true;
    try {
      const blob = await captureCameraImage();
      const formData = new FormData();
      formData.append("file", blob, "camera.jpg");

      const response = await fetch("http://127.0.0.1:8000/analyze-face", {
        method: "POST",
        body: formData
      });
      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string" ? data.detail : "Facial analysis failed."
        );
      }

      const sample = {
        timestamp: new Date().toISOString(),
        emotion: data.face_emotion,
        emotion_scores: data.emotion_scores
      };

      facialSamplesRef.current = [...facialSamplesRef.current, sample];
      setFacialSampleCount(facialSamplesRef.current.length);
      setFaceResult(data);
      setAnalysisError("");
      return true;
    } catch (error) {
      setAnalysisError(error.message || "Could not capture facial sample.");
      return false;
    } finally {
      samplingRef.current = false;
    }
  }

  async function analyzeFace() {
    if (!cameraActive) {
      setAnalysisError("Please start the camera first.");
      return;
    }

    setAnalysisLoading(true);
    setAnalysisError("");
    await captureFacialSample();
    setAnalysisLoading(false);
  }

  async function analyzeJournal() {
    if (!journal.trim()) {
      setTextError("Please write something in your journal first.");
      return;
    }

    try {
      setTextLoading(true);
      setTextError("");
      setTextResult(null);

      const response = await fetch(
        "http://127.0.0.1:8000/analyze-text",
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json"
          },
          body: JSON.stringify({
            journal_text: journal
          })
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Journal analysis failed."
        );
      }

      setTextResult(data);
    } catch (error) {
      setTextError(error.message);
      console.error(error);
    } finally {
      setTextLoading(false);
    }
  }

  async function fetchCheckinHistory() {
    try {
      setHistoryLoading(true);
      setHistoryError("");

      const response = await fetch(
        "http://127.0.0.1:8000/checkins"
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Could not load check-in history."
        );
      }

      setCheckinHistory(data.checkins || []);
    } catch (error) {
      setHistoryError(error.message);
    } finally {
      setHistoryLoading(false);
    }
  }

function getEmotionVector(vector) {
  if (!vector) return null;

  try {
    const parsed =
      typeof vector === "string" ? JSON.parse(vector) : vector;

    if (Array.isArray(parsed)) {
      const emotions = [
        "joy",
        "sadness",
        "anger",
        "fear",
        "surprise",
        "disgust",
        "neutral"
      ];

      return Object.fromEntries(
        emotions.map((emotion, index) => [
          emotion,
          Number(parsed[index] || 0)
        ])
      );
    }

    return parsed;
  } catch {
    return null;
  }
}

function getFacialSamples(entry) {
  if (!entry.facial_samples) return [];

  try {
    return typeof entry.facial_samples === "string"
      ? JSON.parse(entry.facial_samples)
      : entry.facial_samples;
  } catch {
    return [];
  }
}
function getEmotionTrendData() {
  return [...checkinHistory]
    .filter(entry => entry.fused_vector && entry.timestamp)
    .sort(
      (a, b) =>
        new Date(a.timestamp) - new Date(b.timestamp)
    )
    .map(entry => {
      const emotions = getEmotionVector(entry.fused_vector);

      return {
        date: new Date(entry.timestamp).toLocaleDateString(
          "en-IN",
          { day: "2-digit", month: "short" }
        ),
        ...emotions
      };
    });
}
 function getEmotionComparisonData() {
  return [...checkinHistory]
    .filter(entry => entry.text_emotion && entry.face_emotion)
    .sort(
      (a, b) =>
        new Date(a.timestamp) - new Date(b.timestamp)
    )
    .map(entry => ({
      date: new Date(entry.timestamp).toLocaleDateString(
        "en-IN",
        { day: "2-digit", month: "short" }
      ),
      "Text Emotion": entry.text_emotion,
      "Facial Emotion": entry.face_emotion
    }));
} // STREAMING COMPANION CHAT
  async function sendChatMessage() {
    const messageToSend = chatInput.trim();

    if (!messageToSend || chatLoading) return;

    const previousMessages = chatMessages.slice(-4);

    setChatMessages(previous => [
      ...previous,
      {
        role: "user",
        content: messageToSend
      },
      {
        role: "assistant",
        content: ""
      }
    ]);

    setChatInput("");
    setChatLoading(true);
    setChatError("");

    try {
      const response = await fetch(
        "http://127.0.0.1:8000/companion",
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json"
          },
          body: JSON.stringify({
            message: messageToSend,
            conversation_history: previousMessages
          })
        }
      );

      if (!response.ok) {
        let errorMessage = "Unable to get a response.";

        try {
          const data = await response.json();
          errorMessage = data.detail || errorMessage;
        } catch {
          // Keep the default error message.
        }

        throw new Error(errorMessage);
      }

      if (!response.body) {
        throw new Error("Streaming is not supported by this response.");
      }

      const reader = response.body.getReader();
      console.log("Streaming reader started");

      let chunkCount = 0;
      const decoder = new TextDecoder();

      let buffer = "";
      let assistantResponse = "";

      while (true) {
        const { value, done } = await reader.read();
        if (value) {
        chunkCount++;
        console.log("Chunk received:", chunkCount);
        }
        if (done) break;

        buffer += decoder.decode(value, { stream: true });

        const lines = buffer.split("\n");
        buffer = lines.pop() || "";

        for (const line of lines) {
          if (!line.trim()) continue;

          const chunk = JSON.parse(line);

          if (chunk.error) {
            throw new Error(chunk.error);
          }

          if (chunk.response) {
            assistantResponse += chunk.response;

            setChatMessages(previous => {
              const updated = [...previous];
              const lastIndex = updated.length - 1;

              updated[lastIndex] = {
                role: "assistant",
                content: assistantResponse
              };

              return updated;
            });
          }
        }
      }

      buffer += decoder.decode();

      if (buffer.trim()) {
        const chunk = JSON.parse(buffer);

        if (chunk.error) {
          throw new Error(chunk.error);
        }

        if (chunk.response) {
          assistantResponse += chunk.response;

          setChatMessages(previous => {
            const updated = [...previous];
            const lastIndex = updated.length - 1;

            updated[lastIndex] = {
              role: "assistant",
              content: assistantResponse
            };

            return updated;
          });
        }
      }

      if (!assistantResponse) {
        throw new Error("The Companion returned an empty response.");
      }

    } catch (error) {
      setChatError(
        error.message || "Could not connect to MindPulse Companion."
      );

      setChatMessages(previous => {
        const updated = [...previous];

        if (
          updated.length > 0 &&
          updated[updated.length - 1].role === "assistant" &&
          !updated[updated.length - 1].content
        ) {
          updated.pop();
        }

        return updated;
      });

    } finally {
      setChatLoading(false);
    }
  }

  // COMPLETE DAILY CHECK-IN
  async function completeCheckin() {
    if (!journal.trim()) {
      setCheckinError("Please write your journal entry first.");
      return;
    }

    if (includeFace && !cameraActive) {
      setCheckinError(
        "Please start your camera or turn off facial analysis."
      );
      return;
    }

    try {
      setCheckinLoading(true);
      setCheckinError("");
      setCheckinResult(null);

      const formData = new FormData();

      formData.append("journal_text", journal);
      formData.append("mood_score", String(moodScore));
      formData.append("sleep_hours", String(sleepHours));
      formData.append("screen_time", String(screenTime));

      if (includeFace) {
        // Wait for an automatic sample already being processed, then take
        // one final sample before submitting the check-in.
        while (samplingRef.current) {
          await new Promise(resolve => setTimeout(resolve, 150));
        }
        await captureFacialSample();
        formData.append(
          "facial_samples",
          JSON.stringify(facialSamplesRef.current)
        );
      }

      const response = await fetch(
        "http://127.0.0.1:8000/complete-checkin",
        {
          method: "POST",
          body: formData
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Could not complete check-in."
        );
      }

      setCheckinResult(data);
      setTextResult(null);
      setFaceResult(null);
      facialSamplesRef.current = [];
      setFacialSampleCount(0);

      await fetchCheckinHistory();

    } catch (error) {
      setCheckinError(error.message);
      console.error(error);
    } finally {
      setCheckinLoading(false);
    }
  }

  function getAverage(field) {
    const values = checkinHistory
      .map(entry => Number(entry[field]))
      .filter(value => Number.isFinite(value));

    if (values.length === 0) return "—";

    return (
      values.reduce((total, value) => total + value, 0) /
      values.length
    ).toFixed(1);
  }

  useEffect(() => {
    if (!cameraActive || !includeFace) return;

    facialSamplesRef.current = [];
    setFacialSampleCount(0);

    // Take one sample immediately, then continue every 8 seconds.
    captureFacialSample();
    const intervalId = setInterval(() => {
      captureFacialSample();
    }, 8000);

    return () => clearInterval(intervalId);
  }, [cameraActive, includeFace]);

  useEffect(() => {
    fetchCheckinHistory();

    return () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach(track => track.stop());
      }
    };
  }, []);

  return (
    <div className="app">

      <aside className="sidebar">
        <h2>MindPulse</h2>

        <p className="tagline">
          Your space to understand yourself.
        </p>

        <nav>
          <button className="nav-item active">
            <BookOpen size={18} /> Daily Check-in
          </button>

          <button
            className="nav-item"
            onClick={() =>
              document.getElementById("companion")?.scrollIntoView({
                behavior: "smooth"
              })
            }
          >
            <MessageCircle size={18} /> Companion
          </button>

          <button
            className="nav-item"
            onClick={() =>
              document.getElementById("dashboard")?.scrollIntoView({
                behavior: "smooth"
              })
            }
          >
            <LayoutDashboard size={18} /> Dashboard
          </button>
        </nav>

        <div className="sidebar-bottom">
          <Heart size={18} />
          <span>Your feelings matter.</span>
        </div>
      </aside>

      <main className="workspace">

        <header>
          <div>
            <h1>Your personal wellness space</h1>
            <p>Take a moment. Check in with yourself.</p>
          </div>
        </header>

        <section className="content-grid">

          <div className="left-panel">

            <div className="card journal-card">
              <h3>Today's Journal</h3>

              <p>
                Write freely. There is no right or wrong way.
              </p>

              <textarea
                placeholder="What's on your mind today?"
                value={journal}
                onChange={e => {
                  setJournal(e.target.value);
                  setTextResult(null);
                  setTextError("");
                  setCheckinResult(null);
                  setCheckinError("");
                }}
              />

              <div className="journal-footer">
                <span>{journal.length} characters</span>

                <button
                  className="primary-button"
                  onClick={analyzeJournal}
                  disabled={textLoading}
                >
                  {textLoading ? "Analysing..." : "Analyse Journal"}
                </button>
              </div>

              {textError && (
                <p className="error-message">{textError}</p>
              )}

              {textResult && (
                <div className="face-result">
                  <h3>Journal Emotion Analysis</h3>

                  <p>
                    Dominant emotion:{" "}
                    <strong>{textResult.text_emotion}</strong>
                  </p>

                  <h4>Emotion scores</h4>

                  {Object.entries(textResult.emotion_scores).map(
                    ([emotion, score]) => (
                      <p key={emotion}>
                        {emotion}: {(score * 100).toFixed(1)}%
                      </p>
                    )
                  )}

                  <p className="camera-note">
                    These scores are model estimates based on
                    the text, not a definitive assessment of how
                    you feel.
                  </p>
                </div>
              )}
            </div>

            <div className="card habits-card">
              <h3>Daily Check-in</h3>

              <label>
                How are you feeling today? ({moodScore}/10)
              </label>

              <input
                type="range"
                min="1"
                max="10"
                value={moodScore}
                onChange={e => setMoodScore(Number(e.target.value))}
              />

              <label>Hours of sleep</label>

              <input
                type="number"
                min="0"
                max="24"
                step="0.5"
                value={sleepHours}
                onChange={e => setSleepHours(e.target.value)}
              />

              <label>Screen time (hours)</label>

              <input
                type="number"
                min="0"
                max="24"
                step="0.5"
                value={screenTime}
                onChange={e => setScreenTime(e.target.value)}
              />

              <label>
                <input
                  type="checkbox"
                  checked={includeFace}
                  onChange={e => setIncludeFace(e.target.checked)}
                />
                Include optional facial expression analysis
              </label>

              {includeFace && (
                <p className="camera-note">
                  Facial samples collected this session: {facialSampleCount}
                </p>
              )}

              <button
                className="primary-button"
                onClick={completeCheckin}
                disabled={checkinLoading}
              >
                {checkinLoading
                  ? "Completing Check-in..."
                  : "Complete Check-in"}
              </button>

              {checkinError && (
                <p className="error-message">{checkinError}</p>
              )}

              {checkinResult && (
                <div className="face-result">
                  <h3>Check-in Completed</h3>

                  <p>
                    <strong>Journal emotion:</strong>{" "}
                    {checkinResult.text_emotion}
                  </p>

                  <p>
                    <strong>Facial expression:</strong>{" "}
                    {checkinResult.face_emotion || "Not analysed"}
                  </p>

                  <p>
                    <strong>Combined emotion:</strong>{" "}
                    {checkinResult.fused_emotion}
                  </p>

                  <p>
                    <strong>Wellness Strain Score:</strong>{" "}
                    {checkinResult.wellness_score}/100
                  </p>

                  <p>
                    <strong>Wellness Strain Level:</strong>{" "}
                    {checkinResult.wellness_label}
                  </p>

                  {checkinResult.similarity_score !== null && (
                    <p>
                      <strong>Text-face similarity:</strong>{" "}
                      {checkinResult.similarity_score}
                    </p>
                  )}

                  {checkinResult.discordance_score !== null && (
                    <p>
                      <strong>Text-face discordance:</strong>{" "}
                      {checkinResult.discordance_score}
                    </p>
                  )}

                  <h4>Combined emotion scores</h4>

                  {Object.entries(checkinResult.emotion_scores).map(
                    ([emotion, score]) => (
                      <p key={emotion}>
                        {emotion}: {(score * 100).toFixed(1)}%
                      </p>
                    )
                  )}

                  <p className="camera-note">
                    Your check-in has been saved. Wellness Strain
                    is an experimental indicator, not a diagnosis.
                  </p>
                </div>
              )}
            </div>

            <div className="card history-card">
              <div className="journal-footer">
                <h3>Previous Check-ins</h3>

                <button
                  className="primary-button"
                  onClick={fetchCheckinHistory}
                  disabled={historyLoading}
                >
                  {historyLoading ? "Refreshing..." : "Refresh History"}
                </button>
              </div>

              {historyError && (
                <p className="error-message">{historyError}</p>
              )}

              {historyLoading && checkinHistory.length === 0 && (
                <p>Loading your check-in history...</p>
              )}

              {!historyLoading &&
                checkinHistory.length === 0 &&
                !historyError && (
                  <p>
                    No previous check-ins yet. Complete your first
                    check-in to see it here.
                  </p>
                )}

              {checkinHistory.map((entry, index) => (
                <div className="face-result" key={entry.id ?? index}>
                  <h4>
                    Check-in{" "}
                    {entry.timestamp
                      ? `• ${new Date(entry.timestamp).toLocaleString()}`
                      : `#${entry.id ?? index + 1}`}
                  </h4>

                  <p><strong>Journal:</strong> {entry.journal_text}</p>
                  <p><strong>Journal emotion:</strong> {entry.text_emotion || "Not available"}</p>
                  <p><strong>Facial expression:</strong> {entry.face_emotion || "Not analysed"}</p>
                  <p><strong>Combined emotion:</strong> {entry.fused_emotion || "Not available"}</p>
                  <p><strong>Mood:</strong> {entry.mood_score ?? "—"}/10</p>
                  <p><strong>Sleep:</strong> {entry.sleep_hours ?? "—"} hours</p>
                  <p><strong>Screen time:</strong> {entry.screen_time ?? "—"} hours</p>
                  <p><strong>Wellness Strain:</strong> {entry.wellness_score ?? "—"}/100</p>
                  <p><strong>Level:</strong> {entry.wellness_label || "Not available"}</p>
                </div>
              ))}
            </div>

            {/* MINDPULSE COMPANION */}
            <div className="card chatbot-card" id="companion">
              <h3>
                <MessageCircle size={18} /> MindPulse Companion
              </h3>

              <p>Talk about your day whenever you need to.</p>

              <div className="chat-messages">
                {chatMessages.length === 0 && (
                  <div className="chat-welcome">
                    <p>Hello! I'm your MindPulse Companion.</p>
                    <p>What's on your mind today?</p>
                  </div>
                )}

                {chatMessages.map((chatMessage, index) => (
                  <div
                    key={index}
                    className={`chat-message ${chatMessage.role}`}
                  >
                    {chatMessage.content ||
                      (chatLoading && chatMessage.role === "assistant"
                        ? "Thinking..."
                        : "")}
                  </div>
                ))}
              </div>

              {chatError && (
                <p className="error-message">{chatError}</p>
              )}

              <div className="chat-input-area">
                <input
                  type="text"
                  placeholder="Share what's on your mind..."
                  value={chatInput}
                  onChange={e => setChatInput(e.target.value)}
                  onKeyDown={e => {
                    if (e.key === "Enter") sendChatMessage();
                  }}
                  disabled={chatLoading}
                />

                <button
                  type="button"
                  aria-label="Send message"
                  onClick={sendChatMessage}
                  disabled={chatLoading || !chatInput.trim()}
                >
                  <Send size={18} />
                </button>
              </div>
            </div>

          </div>

          <div className="right-panel">

            <div className="card camera-card">
              <h3>
                <Camera size={18} /> Your Live Space
              </h3>

              <div className="camera-preview">
                <video
                  ref={videoRef}
                  autoPlay
                  muted
                  playsInline
                />

                {!cameraActive && (
                  <div className="camera-overlay">
                    <Camera size={40} />
                    <p>Your camera preview will appear here.</p>
                  </div>
                )}
              </div>

              <div className="camera-controls">

                {!cameraActive ? (
                  <button
                    className="primary-button"
                    onClick={startCamera}
                  >
                    Start Camera
                  </button>
                ) : (
                  <button
                    className="stop-button"
                    onClick={stopCamera}
                  >
                    Stop Camera
                  </button>
                )}

               {cameraActive && includeFace && (
  <p className="camera-note">
    Automatic facial analysis is active.
    Samples collected: {facialSampleCount}
  </p>
)}

                {cameraError && (
                  <p className="error-message">{cameraError}</p>
                )}

                {analysisError && (
                  <p className="error-message">{analysisError}</p>
                )}
              </div>

              {faceResult && (
                <div className="face-result">
                  <h3>Facial Expression Estimate</h3>

                  <p>
                    Dominant expression:{" "}
                    <strong>{faceResult.face_emotion}</strong>
                  </p>

                  <h4>Emotion scores</h4>

                  {Object.entries(faceResult.emotion_scores).map(
                    ([emotion, score]) => (
                      <p key={emotion}>
                        {emotion}: {(score * 100).toFixed(1)}%
                      </p>
                    )
                  )}
                </div>
              )}

              <canvas
                ref={canvasRef}
                style={{ display: "none" }}
              />

              <p className="camera-note">
                Facial analysis is optional. When enabled, MindPulse estimates
                facial-expression scores every 8 seconds while the camera is on.
                Only scores and timestamps are stored, not camera images. These
                estimates are experimental and do not establish how you feel.
              </p>

              {includeFace && cameraActive && (
                <p className="camera-note">
                  Automatic facial samples collected: {facialSampleCount}
                </p>
              )}
            </div>

            <div className="card insight-card">
              <h3>Daily Reflection</h3>

              <p>
                Your wellness journey starts with understanding
                your own patterns.
              </p>
            </div>

          </div>

        </section>

        
<section id="dashboard" className="dashboard-section">
  <div className="card">
    <h2>MindPulse Dashboard</h2>

    <p>
      Your wellness patterns based on saved check-ins.
    </p>

    <button
      className="primary-button"
      onClick={fetchCheckinHistory}
      disabled={historyLoading}
    >
      {historyLoading ? "Updating..." : "Refresh Dashboard"}
    </button>

    {historyError && (
      <p className="error-message">{historyError}</p>
    )}

    <div className="dashboard-stats">
      <div className="card">
        <h3>Total Check-ins</h3>
        <h2>{checkinHistory.length}</h2>
      </div>

      <div className="card">
        <h3>Average Mood</h3>
        <h2>{getAverage("mood_score")}/10</h2>
      </div>

      <div className="card">
        <h3>Average Sleep</h3>
        <h2>{getAverage("sleep_hours")} hrs</h2>
      </div>

      <div className="card">
        <h3>Average Screen Time</h3>
        <h2>{getAverage("screen_time")} hrs</h2>
      </div>
    </div>

    {/* EMOTION TRENDS */}
    <div className="card emotion-trends-card">
      <h3>Emotion Trends</h3>
      <p>How your detected emotions change across check-ins.</p>

      {getEmotionTrendData().length === 0 ? (
        <p>Complete a check-in to see your emotion trends.</p>
      ) : (
        <ResponsiveContainer width="100%" height={320}>
          <LineChart data={getEmotionTrendData()}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="date" />
            <YAxis
              domain={[0, 1]}
              tickFormatter={value =>
                `${Math.round(value * 100)}%`
              }
            />
            <Tooltip
              formatter={value =>
                `${(Number(value) * 100).toFixed(1)}%`
              }
            />
            <Legend />

            <Line type="monotone" dataKey="joy" stroke="#D9A441" />
            <Line type="monotone" dataKey="sadness" stroke="#6487A5" />
            <Line type="monotone" dataKey="anger" stroke="#C65D4B" />
            <Line type="monotone" dataKey="fear" stroke="#9276A8" />
            <Line type="monotone" dataKey="surprise" stroke="#D68C53" />
            <Line type="monotone" dataKey="disgust" stroke="#789477" />
            <Line type="monotone" dataKey="neutral" stroke="#888888" />
          </LineChart>
        </ResponsiveContainer>
      )}
    </div>

    {/* TEXT VS FACIAL EMOTION */}
    <div className="card">
      <h3>Text vs Facial Emotion</h3>
      <p>
        Comparison of emotions detected from your journal
        and facial samples.
      </p>

      {getEmotionComparisonData().length === 0 ? (
        <p>
          Complete a check-in with facial analysis enabled
          to see comparisons.
        </p>
      ) : (
        <div className="emotion-comparison-list">
          {getEmotionComparisonData().map((entry, index) => (
            <div className="comparison-row" key={index}>
              <strong>{entry.date}</strong>

              <span>
                Text: {entry["Text Emotion"]}
              </span>

              <span>
                Face: {entry["Facial Emotion"]}
              </span>

              <span>
                {entry["Text Emotion"] === entry["Facial Emotion"]
                  ? "Match"
                  : "Different"}
              </span>
            </div>
          ))}
        </div>
      )}
    </div>

    {/* WELLNESS STRAIN */}
    <div className="card">
      <h3>Wellness Strain Overview</h3>

      {checkinHistory.length === 0 ? (
        <p>Complete a check-in to see your wellness data.</p>
      ) : (
        checkinHistory.map((entry, index) => (
          <p key={entry.id ?? index}>
            {entry.timestamp
              ? new Date(entry.timestamp).toLocaleString()
              : `Check-in ${index + 1}`}
            {" — "}
            {entry.wellness_score ?? "—"}/100
            {" · "}
            {entry.wellness_label || "Not available"}
          </p>
        ))
      )}

      <p className="camera-note">
        Wellness Strain is an experimental indicator,
        not a medical diagnosis.
      </p>
    </div>
  </div>
</section>


        <section id="history" className="history-section">
          <div className="card">
            <h2>Previous Check-ins</h2>

            <p>
              Your saved journal and daily check-in records.
            </p>

            <button
              className="primary-button"
              onClick={fetchCheckinHistory}
              disabled={historyLoading}
            >
              {historyLoading ? "Loading..." : "Refresh History"}
            </button>

            {historyError && (
              <p className="error-message">{historyError}</p>
            )}

            {checkinHistory.length === 0 ? (
              <p>No saved check-ins yet.</p>
            ) : (
              checkinHistory.map((entry, index) => (
                <div className="face-result" key={entry.id ?? index}>
                  <h3>
                    Check-in {checkinHistory.length - index}
                  </h3>

                  <p>
                    <strong>Date:</strong>{" "}
                    {entry.timestamp
                      ? new Date(entry.timestamp).toLocaleString()
                      : "Not available"}
                  </p>

                  <p>
                    <strong>Journal:</strong>{" "}
                    {entry.journal_text || "—"}
                  </p>

                  <p>
                    <strong>Journal emotion:</strong>{" "}
                    {entry.text_emotion || "—"}
                  </p>

                  <p>
                    <strong>Facial expression:</strong>{" "}
                    {entry.face_emotion || "Not analysed"}
                  </p>

                  <p>
                    <strong>Combined emotion:</strong>{" "}
                    {entry.fused_emotion || "—"}
                  </p>

                  <p>
                    <strong>Mood:</strong>{" "}
                    {entry.mood_score ?? "—"}/10
                  </p>

                  <p>
                    <strong>Sleep:</strong>{" "}
                    {entry.sleep_hours ?? "—"} hours
                  </p>

                  <p>
                    <strong>Screen time:</strong>{" "}
                    {entry.screen_time ?? "—"} hours
                  </p>

                  <p>
                    <strong>Wellness Strain:</strong>{" "}
                    {entry.wellness_score ?? "—"}/100
                    {entry.wellness_label
                      ? ` (${entry.wellness_label})`
                      : ""}
                  </p>
                </div>
              ))
            )}
          </div>
        </section>

      </main>
    </div>
  );
}

export default App;
