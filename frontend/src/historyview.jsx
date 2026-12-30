import { useState } from "react";

const dayKey = entry => (entry.timestamp || "").slice(0, 10);

const formatDay = key =>
  key
    ? new Date(`${key}T00:00:00`).toLocaleDateString("en-IN", {
        day: "numeric",
        month: "short",
        year: "numeric"
      })
    : "Undated";

function HistoryView({ history, loading, error, onRefresh }) {
  const [selected, setSelected] = useState(null);

  const days = [...new Set(history.map(dayKey))].sort().reverse();
  const active = selected !== null && days.includes(selected) ? selected : days[0];
  const entries = history.filter(entry => dayKey(entry) === active);

  return (
    <div>
      <div className="history-head">
        <h2>Check-in history</h2>
        <button className="primary-button" onClick={onRefresh} disabled={loading}>
          {loading ? "Loading..." : "Refresh"}
        </button>
      </div>

      {error && <p className="error-message">{error}</p>}

      {days.length === 0 ? (
        <div className="card">
          <p>No saved check-ins yet.</p>
        </div>
      ) : (
        <div className="history-layout">
          <div className="card date-list">
            {days.map(day => (
              <button
                key={day}
                className={day === active ? "date-item active" : "date-item"}
                onClick={() => setSelected(day)}
              >
                <span>{formatDay(day)}</span>
                <span>{history.filter(entry => dayKey(entry) === day).length}</span>
              </button>
            ))}
          </div>

          <div className="history-detail">
            {entries.map((entry, index) => (
              <div className="card" key={entry.id ?? index}>
                <h3>
                  {entry.timestamp
                    ? new Date(entry.timestamp).toLocaleTimeString("en-IN", {
                        hour: "numeric",
                        minute: "2-digit"
                      })
                    : "Check-in"}
                </h3>

                <p className="journal-text">{entry.journal_text || "No journal entry."}</p>

                <div className="detail-grid">
                  {[
                    ["Mood", entry.mood_score, "/10"],
                    ["Sleep", entry.sleep_hours, " hrs"],
                    ["Screen time", entry.screen_time, " hrs"],
                    ["Wellness strain", entry.wellness_score, "/100"],
                    ["Journal emotion", entry.text_emotion, ""],
                    ["Face", entry.face_emotion, ""],
                    ["Combined", entry.fused_emotion, ""]
                  ].map(([label, value, unit]) => (
                    <div key={label}>
                      <span>{label}</span>
                      <strong>{value === null || value === undefined ? "—" : `${value}${unit}`}</strong>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

export default HistoryView;