import { useState, useEffect } from "react";
import { createPortal } from "react-dom";

const KEY = "mindpulse-reminders";

function loadSettings() {
  try {
    return JSON.parse(localStorage.getItem(KEY)) || { on: false, time: "20:00", sentOn: "" };
  } catch {
    return { on: false, time: "20:00", sentOn: "" };
  }
}

function Reminders({ history }) {
  const [settings, setSettings] = useState(loadSettings);
  const [message, setMessage] = useState("");

  useEffect(() => {
    localStorage.setItem(KEY, JSON.stringify(settings));
  }, [settings]);

  useEffect(() => {
    if (!settings.on) return;

    function check() {
      if (!("Notification" in window) || Notification.permission !== "granted") return;

      const now = new Date();
      const today = now.toLocaleDateString("en-CA");
      const time = now.toTimeString().slice(0, 5);
      if (settings.sentOn === today || time < settings.time) return;

      const last = history
        .map(entry => (entry.timestamp || "").slice(0, 10))
        .sort()
        .pop();
      if (last === today) return;

      const gap = last ? Math.round((new Date(today) - new Date(last)) / 86400000) : 0;
      const body =
        gap >= 3
          ? "It has been a few days. Check in whenever you are ready."
          : "A quick check-in is waiting for you.";

      new Notification("MindPulse", { body });
      setSettings(previous => ({ ...previous, sentOn: today }));
    }

    check();
    const id = setInterval(check, 30000);
    return () => clearInterval(id);
  }, [settings, history]);

  async function toggle(field, on) {
    setMessage("");

    if (on) {
      if (!("Notification" in window)) {
        setMessage("This browser does not support notifications.");
        return;
      }
      const permission = await Notification.requestPermission();
      if (permission !== "granted") {
        setMessage("Notifications are blocked. Allow them in your browser site settings.");
        return;
      }
    }

    setSettings(previous => ({ ...previous, [field]: on, asked: true }));
  }

  const popup = !settings.on && !settings.asked && (
    <div
      className="card"
      role="dialog"
      aria-label="Turn on reminders"
      style={{
        position: "fixed",
        top: 24,
        left: "50%",
        transform: "translateX(-50%)",
        width: "min(420px, calc(100vw - 32px))",
        zIndex: 60,
        boxShadow: "0 20px 55px rgba(28,28,33,.25)"
      }}
    >
      <h3>Want a gentle daily reminder?</h3>
      <p>We can remind you to check in while MindPulse is open. You can change this any time on the Dashboard.</p>
      {message && <p className="error-message">{message}</p>}
      <div style={{ display: "flex", gap: 12 }}>
        <button className="primary-button" onClick={() => toggle("on", true)}>
          Turn on
        </button>
        <button
          className="stop-button"
          onClick={() => setSettings(previous => ({ ...previous, asked: true }))}
        >
          Not now
        </button>
      </div>
    </div>
  );

  return (
    <div className="card" style={{ marginBottom: 32 }}>
      {popup && createPortal(popup, document.body)}
      <h3>Reminders</h3>
      <p>Works while MindPulse is open in a browser tab.</p>

      <p>
        <label>
          <input type="checkbox" checked={settings.on} onChange={e => toggle("on", e.target.checked)} />
          {" "}Remind me to check in
        </label>
      </p>

      <p>
        <label>
          <input
            type="checkbox"
            checked={Boolean(settings.checkIn)}
            onChange={e => toggle("checkIn", e.target.checked)}
          />
          {" "}Check on me if I go quiet after a difficult chat
        </label>
      </p>

      <p>
        Time{" "}
        <input
          type="time"
          value={settings.time}
          onChange={e => setSettings(previous => ({ ...previous, time: e.target.value, sentOn: "" }))}
        />
      </p>

      {message && <p className="error-message">{message}</p>}
    </div>
  );
}

export default Reminders;