import { useState, useRef, useEffect } from "react";
import {
  Heart,
  Camera,
  BookOpen,
  MessageCircle,
  LayoutDashboard,
  Send
} from "lucide-react";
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
import "./App.css";
import ReportCard from "./ReportCard";
import Reminders from "./Reminders";

const API = "http://127.0.0.1:8000";

function App() {
  const [view, setView] = useState("journal");
  const [checkOnMe, setCheckOnMe] = useState(null);
  const quietTimerRef = useRef(null);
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
  const [rejectedCount, setRejectedCount] = useState(0);
  const [rejectReason, setRejectReason] = useState("");
  const [faceNotice, setFaceNotice] = useState("");
  const [cameraActive, setCameraActive] = useState(false);
  const [cameraError, setCameraError] = useState("");
  const [includeFace, setIncludeFace] = useState(false);

  const [faceResult, setFaceResult] = useState(null);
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

  function resetFacialSamples() {
    facialSamplesRef.current = [];
    setFacialSampleCount(0);
    setRejectedCount(0);
    setRejectReason("");
    setFaceResult(null);
    setAnalysisError("");
  }

  function getStableEstimate(samples) {
    const recent = samples.slice(-3);
    if (recent.length < 2) return null;

    const counts = {};
    recent
      .filter(sample => sample.prediction_status !== "uncertain")
      .forEach(sample => {
        counts[sample.emotion] = (counts[sample.emotion] || 0) + 1;
      });

    const best = Object.entries(counts).sort((a, b) => b[1] - a[1])[0];
    if (!best || best[1] < 2) return { emotion: null };

    return { emotion: best[0], agreeing: best[1], total: recent.length };
  }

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
      setCameraError("Camera access failed. Please check browser permissions.");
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
    resetFacialSamples();
  }

  async function captureCameraImage() {
    const video = videoRef.current;
    const canvas = canvasRef.current;

    if (!video || !cameraActive || !video.videoWidth) {
      throw new Error("Camera image is not ready. Try again.");
    }

    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);

    const blob = await new Promise(resolve => {
      canvas.toBlob(resolve, "image/jpeg", 0.9);
    });

    if (!blob) {
      throw new Error("Could not capture camera image.");
    }

    return blob;
  }

  async function captureFacialSample() {
    if (!cameraActive || samplingRef.current) return false;

    samplingRef.current = true;
    try {
      const blob = await captureCameraImage();
      const formData = new FormData();
      formData.append("file", blob, "camera.jpg");

      const response = await fetch(`${API}/analyze-face`, {
        method: "POST",
        body: formData
      });
      const data = await response.json();

      if (!response.ok) {
        const reason =
          typeof data.detail === "string" ? data.detail : "Facial analysis failed.";
        if (response.status === 400 || response.status === 422) {
          setRejectedCount(count => count + 1);
          setRejectReason(reason);
          setAnalysisError("");
          return false;
        }
        throw new Error(reason);
      }

      const sample = {
        timestamp: new Date().toISOString(),
        emotion: data.face_emotion,
        emotion_scores: data.emotion_scores,
        quality: data.quality,
        quality_weight: data.quality_weight,
        prediction_status: data.prediction_status,
        prediction_strength: data.prediction_strength,
        prediction_margin: data.prediction_margin
      };

      facialSamplesRef.current = [...facialSamplesRef.current, sample];
      setFacialSampleCount(facialSamplesRef.current.length);
      setFaceResult(data);
      setRejectReason("");
      setAnalysisError("");
      return true;
    } catch (error) {
      setAnalysisError(error.message || "Could not capture facial sample.");
      return false;
    } finally {
      samplingRef.current = false;
    }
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

      const response = await fetch(`${API}/analyze-text`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ journal_text: journal })
      });
      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string" ? data.detail : "Journal analysis failed."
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

      const response = await fetch(`${API}/checkins`);
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Could not load check-in history.");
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
      const parsed = typeof vector === "string" ? JSON.parse(vector) : vector;

      if (Array.isArray(parsed)) {
        const emotions = ["joy", "sadness", "anger", "fear", "surprise", "disgust", "neutral"];
        return Object.fromEntries(
          emotions.map((emotion, index) => [emotion, Number(parsed[index] || 0)])
        );
      }

      return parsed;
    } catch {
      return null;
    }
  }

  function formatShortDate(timestamp) {
    return new Date(timestamp).toLocaleDateString("en-IN", {
      day: "2-digit",
      month: "short"
    });
  }

  function getEmotionTrendData() {
    return [...checkinHistory]
      .filter(entry => entry.fused_vector && entry.timestamp)
      .sort((a, b) => new Date(a.timestamp) - new Date(b.timestamp))
      .map(entry => ({
        date: formatShortDate(entry.timestamp),
        ...getEmotionVector(entry.fused_vector)
      }));
  }

  function getEmotionComparisonData() {
    return [...checkinHistory]
      .filter(entry => entry.text_emotion && entry.face_emotion)
      .sort((a, b) => new Date(a.timestamp) - new Date(b.timestamp))
      .map(entry => ({
        date: formatShortDate(entry.timestamp),
        text: entry.text_emotion,
        face: entry.face_emotion
      }));
  }

  function updateReply(content) {
    setChatMessages(previous => {
      const updated = [...previous];
      updated[updated.length - 1] = { role: "assistant", content };
      return updated;
    });
  }

  function cancelQuietCheck() {
    clearTimeout(quietTimerRef.current);
  }

  function scheduleQuietCheck(urgent) {
    cancelQuietCheck();
    quietTimerRef.current = setTimeout(() => {
      let allowed = false;
      try {
        allowed = JSON.parse(localStorage.getItem("mindpulse-reminders"))?.checkIn;
      } catch {
        allowed = false;
      }

      if (!allowed) return;

      setCheckOnMe({ urgent });

      if ("Notification" in window && Notification.permission === "granted") {
        const note = new Notification("MindPulse", {
          body: "Just checking in. How are you doing? You matter."
        });
        note.onclick = () => {
          window.focus();
          setView("chat");
        };
      }
    }, (urgent ? 2 : 5) * 60 * 1000);
  }

  async function loadChatHistory() {
    try {
      const response = await fetch(`${API}/chat-history`);
      if (!response.ok) throw new Error();
      const data = await response.json();
      setChatMessages(data.messages || []);
    } catch {
      setChatError("Could not load your earlier chat.");
    }
  }

  async function deleteChatHistory() {
    if (!window.confirm("Delete your whole chat history? This cannot be undone.")) return;

    try {
      const response = await fetch(`${API}/chat-history`, { method: "DELETE" });
      if (!response.ok) throw new Error();
      setChatMessages([]);
      setChatError("");
      cancelQuietCheck();
      setCheckOnMe(null);
    } catch {
      setChatError("Could not delete your chat history.");
    }
  }

  async function sendChatMessage() {
    const messageToSend = chatInput.trim();

    if (!messageToSend || chatLoading) return;

    setChatMessages(previous => [
      ...previous,
      { role: "user", content: messageToSend },
      { role: "assistant", content: "" }
    ]);

    setChatInput("");
    setChatLoading(true);
    setChatError("");
    cancelQuietCheck();
    setCheckOnMe(null);
    let intent = "";

    try {
      const response = await fetch(`${API}/companion`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: messageToSend })
      });

      if (!response.ok) {
        let errorMessage = "Unable to get a response.";
        try {
          const data = await response.json();
          errorMessage = data.detail || errorMessage;
        } catch {
          console.error(errorMessage);
        }
        throw new Error(errorMessage);
      }

      if (!response.body) {
        throw new Error("Streaming is not supported by this response.");
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let assistantResponse = "";

      const handleLine = line => {
        if (!line.trim()) return;
        const chunk = JSON.parse(line);
        if (chunk.error) {
          throw new Error(chunk.error);
        }
        if (chunk.intent) {
          intent = chunk.intent;
        }
        if (chunk.response) {
          assistantResponse += chunk.response;
          updateReply(assistantResponse);
        }
      };

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() || "";
        lines.forEach(handleLine);
      }

      handleLine(buffer + decoder.decode());

      if (!assistantResponse) {
        throw new Error("The Companion returned an empty response.");
      }
    } catch (error) {
      setChatError(error.message || "Could not connect to MindPulse Companion.");
      setChatMessages(previous => {
        const updated = [...previous];
        const last = updated[updated.length - 1];
        if (last && last.role === "assistant" && !last.content) {
          updated.pop();
        }
        return updated;
      });
    } finally {
      if (["urgent_support", "sadness", "anxiety"].includes(intent)) {
        scheduleQuietCheck(intent === "urgent_support");
      }
      setChatLoading(false);
    }
  }

  async function completeCheckin() {
    if (!journal.trim()) {
      setCheckinError("Please write your journal entry first.");
      return;
    }

    if (includeFace && !cameraActive) {
      setCheckinError("Please start your camera or turn off facial analysis.");
      return;
    }

    try {
      setCheckinLoading(true);
      setCheckinError("");
      setCheckinResult(null);
      setFaceNotice("");

      const formData = new FormData();
      formData.append("journal_text", journal);
      formData.append("mood_score", String(moodScore));
      formData.append("sleep_hours", String(sleepHours));
      formData.append("screen_time", String(screenTime));

      if (includeFace) {
        while (samplingRef.current) {
          await new Promise(resolve => setTimeout(resolve, 150));
        }
        await captureFacialSample();
        if (facialSamplesRef.current.length > 0) {
          formData.append("facial_samples", JSON.stringify(facialSamplesRef.current));
        } else {
          setFaceNotice(
            "Facial analysis was unavailable, so this check-in used your journal text only."
          );
        }
      }

      const response = await fetch(`${API}/complete-checkin`, {
        method: "POST",
        body: formData
      });
      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string" ? data.detail : "Could not complete check-in."
        );
      }

      setCheckinResult(data);
      setTextResult(null);
      resetFacialSamples();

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

    return (values.reduce((total, value) => total + value, 0) / values.length).toFixed(1);
  }

  useEffect(() => {
    if (!cameraActive || !includeFace) return;

    resetFacialSamples();
    captureFacialSample();
    const intervalId = setInterval(captureFacialSample, 3000);

    return () => clearInterval(intervalId);
  }, [cameraActive, includeFace]);

  useEffect(() => {
    fetchCheckinHistory();
    loadChatHistory();

    return () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach(track => track.stop());
      }
    };
  }, []);

  const navItems = [
    { id: "journal", label: "Daily Check-in", Icon: BookOpen },
    { id: "chat", label: "Companion", Icon: MessageCircle },
    { id: "dashboard", label: "Dashboard", Icon: LayoutDashboard }
  ];

  const estimate = getStableEstimate(facialSamplesRef.current);

  const trendData = getEmotionTrendData();
  const comparisonData = getEmotionComparisonData();

  const lines = [
    ["joy", "#D9A441"],
    ["sadness", "#6487A5"],
    ["anger", "#C65D4B"],
    ["fear", "#9276A8"],
    ["surprise", "#D68C53"],
    ["disgust", "#789477"],
    ["neutral", "#888888"]
  ];

  function renderScores(scores) {
    return Object.entries(scores).map(([emotion, score]) => (
      <p key={emotion}>
        {emotion}: {(score * 100).toFixed(1)}%
      </p>
    ));
  }

  return (
    <div className="app">
      <aside className="sidebar">
        <h2>MindPulse</h2>
        <p className="tagline">Your space to understand yourself.</p>

        <nav>
          {navItems.map(({ id, label, Icon }) => (
            <button
              key={id}
              className={view === id ? "nav-item active" : "nav-item"}
              onClick={() => setView(id)}
            >
              <Icon size={18} /> {label}
            </button>
          ))}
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

        <section className="content-grid" hidden={view !== "journal"}>
          <div className="left-panel">
            <div className="card journal-card">
              <h3>Today's Journal</h3>
              <p>Write freely. There is no right or wrong way.</p>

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

              {textError && <p className="error-message">{textError}</p>}

              {textResult && (
                <div className="face-result">
                  <h3>Journal Emotion Analysis</h3>
                  <p>
                    Dominant emotion: <strong>{textResult.text_emotion}</strong>
                  </p>
                  <h4>Emotion scores</h4>
                  {renderScores(textResult.emotion_scores)}
                  <p className="camera-note">
                    These scores are model estimates based on the text, not a
                    definitive assessment of how you feel.
                  </p>
                </div>
              )}
            </div>

            <div className="card habits-card">
              <h3>Daily Check-in</h3>

              <label>How are you feeling today? ({moodScore}/10)</label>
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

              <button
                className="primary-button"
                onClick={completeCheckin}
                disabled={checkinLoading}
              >
                {checkinLoading ? "Completing Check-in..." : "Complete Check-in"}
              </button>

              {checkinError && <p className="error-message">{checkinError}</p>}

              {checkinResult && (
                <div className="face-result">
                  <h3>Check-in Completed</h3>
                  {faceNotice && <p className="camera-note">{faceNotice}</p>}
                  <p><strong>Journal emotion:</strong> {checkinResult.text_emotion}</p>
                  <p><strong>Facial expression:</strong> {checkinResult.face_emotion || "Not analysed"}{checkinResult.face_prediction_status === "uncertain" ? " (uncertain)" : ""}</p>
                  <p><strong>Combined emotion:</strong> {checkinResult.fused_emotion}</p>
                  <p><strong>Wellness Strain Score:</strong> {checkinResult.wellness_score}/100</p>
                  <p><strong>Wellness Strain Level:</strong> {checkinResult.wellness_label}</p>

                  {checkinResult.similarity_score != null && (
                    <p><strong>Text-face similarity:</strong> {checkinResult.similarity_score}</p>
                  )}
                  {checkinResult.discordance_score != null && (
                    <p><strong>Text-face discordance:</strong> {checkinResult.discordance_score}</p>
                  )}

                  <h4>Combined emotion scores</h4>
                  {renderScores(checkinResult.emotion_scores)}

                  <p className="camera-note">
                    Your check-in has been saved. Wellness Strain is an
                    experimental indicator, not a diagnosis.
                  </p>
                </div>
              )}
            </div>
          </div>

          <div className="right-panel">
            <div className="card camera-card">
              <h3>
                <Camera size={18} /> Your Live Space
              </h3>

              <div className="camera-preview">
                <video ref={videoRef} autoPlay muted playsInline />
                {!cameraActive && (
                  <div className="camera-overlay">
                    <Camera size={40} />
                    <p>Your camera preview will appear here.</p>
                  </div>
                )}
              </div>

              <div className="camera-controls">
                {!cameraActive ? (
                  <button className="primary-button" onClick={startCamera}>
                    Start Camera
                  </button>
                ) : (
                  <button className="stop-button" onClick={stopCamera}>
                    Stop Camera
                  </button>
                )}

                {cameraActive && includeFace && (
                  <p className="camera-note">
                    Usable samples: {facialSampleCount}. Rejected: {rejectedCount}.
                  </p>
                )}
                {cameraError && <p className="error-message">{cameraError}</p>}
                {analysisError && <p className="error-message">{analysisError}</p>}
              </div>

              {rejectReason && (
                <p className="camera-note">Last frame skipped: {rejectReason}</p>
              )}

              {faceResult && (
                <div className="face-result">
                  <h3>Facial Expression Estimate</h3>
                  <p>
                    Right now: <strong>{faceResult.face_emotion}</strong>
                    {faceResult.prediction_status === "uncertain" ? " (low confidence)" : ""}
                  </p>
                  {renderScores(faceResult.emotion_scores)}
                  <h4>Over recent samples</h4>
                  {!estimate ? (
                    <p>Collecting more samples...</p>
                  ) : estimate.emotion ? (
                    <p>
                      <strong>{estimate.emotion}</strong> (seen in {estimate.agreeing} of
                      the last {estimate.total} samples)
                    </p>
                  ) : (
                    <p>
                      <strong>Changing or unclear</strong>. Hold one expression for about 10 seconds.
                    </p>
                  )}
                </div>
              )}

              <canvas ref={canvasRef} style={{ display: "none" }} />

              <p className="camera-note">
                Facial analysis is optional. When enabled, MindPulse estimates
                facial-expression scores every 3 seconds while the camera is on.
                Only scores and timestamps are stored, not camera images. These
                estimates are experimental and do not establish how you feel.
              </p>
            </div>

            <div className="card insight-card">
              <h3>Daily Reflection</h3>
              <p>Your wellness journey starts with understanding your own patterns.</p>
            </div>
          </div>
        </section>

        <div className="chat-page" hidden={view !== "chat"}>
          <div className="card chatbot-card">
            <h3>
              <MessageCircle size={18} /> MindPulse Companion
            </h3>
            <p>
              Talk about your day whenever you need to. Chats are saved on this
              computer.
            </p>
            {chatMessages.length > 0 && (
              <button
                className="stop-button"
                style={{ alignSelf: "flex-end", marginBottom: 12 }}
                onClick={deleteChatHistory}
                disabled={chatLoading}
              >
                Delete chat history
              </button>
            )}

            {checkOnMe && (
              <div className="face-result" style={{ margin: "0 0 12px" }}>
                <p>
                  Hey, just checking in. How are you doing right now? Talking to
                  someone you trust can help.
                </p>
                <p>
                  Free support in India: Tele-MANAS 14416.
                  {checkOnMe.urgent && " If you are in immediate danger, call 112 now."}
                </p>
                <button className="primary-button" onClick={() => setCheckOnMe(null)}>
                  Close
                </button>
              </div>
            )}

            <div className="chat-messages">
              {chatMessages.length === 0 && (
                <div className="chat-welcome">
                  <p>Hello! I'm your MindPulse Companion.</p>
                  <p>What's on your mind today?</p>
                </div>
              )}

              {chatMessages.map((chatMessage, index) => (
                <div key={index} className={`chat-message ${chatMessage.role}`}>
                  {chatMessage.content ||
                    (chatLoading && chatMessage.role === "assistant" ? "Thinking... this can take up to 30 seconds" : "")}
                </div>
              ))}
            </div>

            {chatError && <p className="error-message">{chatError}</p>}

            <div className="chat-input-area">
              <input
                type="text"
                placeholder="Share what's on your mind..."
                value={chatInput}
                onChange={e => {
                  setChatInput(e.target.value);
                  cancelQuietCheck();
                }}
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

        <section className="dashboard-section" hidden={view !== "dashboard"}>
          <Reminders history={checkinHistory} />
          <div className="card">
            <h2>MindPulse Dashboard</h2>
            <p>Your wellness patterns based on saved check-ins.</p>

            <button
              className="primary-button"
              onClick={fetchCheckinHistory}
              disabled={historyLoading}
            >
              {historyLoading ? "Updating..." : "Refresh Dashboard"}
            </button>

            {historyError && <p className="error-message">{historyError}</p>}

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

            <div className="card emotion-trends-card">
              <h3>Emotion Trends</h3>
              <p>How your detected emotions change across check-ins.</p>

              {trendData.length === 0 ? (
                <p>Complete a check-in to see your emotion trends.</p>
              ) : (
                <ResponsiveContainer width="100%" height={320}>
                  <LineChart data={trendData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="date" />
                    <YAxis
                      domain={[0, 1]}
                      tickFormatter={value => `${Math.round(value * 100)}%`}
                    />
                    <Tooltip formatter={value => `${(Number(value) * 100).toFixed(1)}%`} />
                    <Legend />
                    {lines.map(([key, color]) => (
                      <Line key={key} type="monotone" dataKey={key} stroke={color} />
                    ))}
                  </LineChart>
                </ResponsiveContainer>
              )}
            </div>

            <div className="card">
              <h3>Text vs Facial Emotion</h3>
              <p>Comparison of emotions detected from your journal and facial samples.</p>

              {comparisonData.length === 0 ? (
                <p>Complete a check-in with facial analysis enabled to see comparisons.</p>
              ) : (
                <div className="emotion-comparison-list">
                  {comparisonData.map((entry, index) => (
                    <div className="comparison-row" key={index}>
                      <strong>{entry.date}</strong>
                      <span>Text: {entry.text}</span>
                      <span>Face: {entry.face}</span>
                      <span>{entry.text === entry.face ? "Match" : "Different"}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>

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
                Wellness Strain is an experimental indicator, not a medical diagnosis.
              </p>
            </div>
          </div>
        </section>

        <section className="history-section" hidden={view !== "dashboard"}>
          <ReportCard history={checkinHistory} />
          <div className="card">
            <h2>Previous Check-ins</h2>
            <p>Your saved journal and daily check-in records.</p>

            <button
              className="primary-button"
              onClick={fetchCheckinHistory}
              disabled={historyLoading}
            >
              {historyLoading ? "Loading..." : "Refresh History"}
            </button>

            {historyError && <p className="error-message">{historyError}</p>}

            {checkinHistory.length === 0 ? (
              <p>No saved check-ins yet.</p>
            ) : (
              checkinHistory.map((entry, index) => (
                <div className="face-result" key={entry.id ?? index}>
                  <h3>Check-in {checkinHistory.length - index}</h3>
                  <p>
                    <strong>Date:</strong>{" "}
                    {entry.timestamp
                      ? new Date(entry.timestamp).toLocaleString()
                      : "Not available"}
                  </p>
                  <p><strong>Journal:</strong> {entry.journal_text || "—"}</p>
                  <p><strong>Journal emotion:</strong> {entry.text_emotion || "—"}</p>
                  <p><strong>Facial expression:</strong> {entry.face_emotion || "Not analysed"}</p>
                  <p><strong>Combined emotion:</strong> {entry.fused_emotion || "—"}</p>
                  <p><strong>Mood:</strong> {entry.mood_score ?? "—"}/10</p>
                  <p><strong>Sleep:</strong> {entry.sleep_hours ?? "—"} hours</p>
                  <p><strong>Screen time:</strong> {entry.screen_time ?? "—"} hours</p>
                  <p>
                    <strong>Wellness Strain:</strong> {entry.wellness_score ?? "—"}/100
                    {entry.wellness_label ? ` (${entry.wellness_label})` : ""}
                  </p>
                </div>
              ))
            )}
          </div>
        </section>

        {view !== "chat" && (
          <button className="chat-fab" onClick={() => setView("chat")}>
            Chat with me
          </button>
        )}
      </main>
    </div>
  );
}

export default App;