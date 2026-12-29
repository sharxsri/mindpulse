import { useState } from "react";
import { jsPDF } from "jspdf";
import autoTable from "jspdf-autotable";

const NOTE = "Self-tracked data with experimental estimates. Not a clinical diagnosis.";

function average(entries, field) {
  const values = entries
    .filter(entry => entry[field] !== null && entry[field] !== undefined)
    .map(entry => Number(entry[field]));
  if (values.length === 0) return "-";
  return (values.reduce((a, b) => a + b, 0) / values.length).toFixed(1);
}

function countEmotions(entries) {
  const counts = {};
  entries.forEach(entry => {
    if (entry.fused_emotion) {
      counts[entry.fused_emotion] = (counts[entry.fused_emotion] || 0) + 1;
    }
  });
  return Object.entries(counts)
    .sort((a, b) => b[1] - a[1])
    .map(([emotion, count]) => `${emotion} (${count})`)
    .join(", ");
}

function ReportCard({ history }) {
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [includeJournal, setIncludeJournal] = useState(false);
  const [includeChat, setIncludeChat] = useState(false);
  const [consent, setConsent] = useState(false);
  const [message, setMessage] = useState("");

  async function downloadReport() {
    const entries = history
      .filter(entry => {
        const day = (entry.timestamp || "").slice(0, 10);
        return day && (!from || day >= from) && (!to || day <= to);
      })
      .sort((a, b) => a.timestamp.localeCompare(b.timestamp));

    if (entries.length === 0) {
      setMessage("No check-ins found in this date range.");
      return;
    }

    setMessage("");
    let themes = [];

    if (includeChat) {
      try {
        const response = await fetch(
          `http://127.0.0.1:8000/chat-themes?start=${from}&end=${to}`
        );
        if (!response.ok) throw new Error();
        themes = (await response.json()).themes;
      } catch {
        setMessage("Could not load chat topics. Try again or untick that option.");
        return;
      }
    }

    const doc = new jsPDF();
    doc.setFontSize(18);
    doc.text("MindPulse Wellness Report", 14, 18);
    doc.setFontSize(10);
    doc.text(
      `${entries[0].timestamp.slice(0, 10)} to ${entries[entries.length - 1].timestamp.slice(0, 10)}, ${entries.length} check-ins`,
      14,
      26
    );

    const half = Math.floor(entries.length / 2);
    const earlier = entries.slice(0, half);
    const later = entries.slice(half);
    const metrics = [
      ["Mood (1-10)", "mood_score"],
      ["Sleep (hours)", "sleep_hours"],
      ["Screen time (hours)", "screen_time"],
      ["Wellness strain (0-100, experimental)", "wellness_score"]
    ];

    autoTable(doc, {
      startY: 32,
      head: [["Measure", "Average", "Earlier half", "Later half"]],
      body: metrics.map(([label, field]) => [
        label,
        average(entries, field),
        average(earlier, field),
        average(later, field)
      ])
    });

    const shortSleep = entries.filter(e => e.sleep_hours !== null && e.sleep_hours < 6).length;
    const highScreen = entries.filter(e => e.screen_time !== null && e.screen_time > 8).length;

    autoTable(doc, {
      startY: doc.lastAutoTable.finalY + 8,
      head: [["Summary"]],
      body: [
        [`Estimated emotions: ${countEmotions(entries) || "not available"}`],
        [`Check-ins with under 6 hours of sleep: ${shortSleep} of ${entries.length}`],
        [`Check-ins with over 8 hours of screen time: ${highScreen} of ${entries.length}`]
      ]
    });

    if (includeChat) {
      autoTable(doc, {
        startY: doc.lastAutoTable.finalY + 8,
        head: [["Topic mentioned in chat (keyword match, not an assessment)", "Days"]],
        body: themes.length
          ? themes.map(item => [item.theme, item.days])
          : [["No listed topics found", "-"]]
      });
    }

    const head = ["Date", "Mood", "Sleep", "Screen", "Strain", "Emotion"];
    if (includeJournal) head.push("Journal");

    autoTable(doc, {
      startY: doc.lastAutoTable.finalY + 8,
      head: [head],
      body: entries.map(entry => {
        const row = [
          entry.timestamp.slice(0, 10),
          entry.mood_score ?? "-",
          entry.sleep_hours ?? "-",
          entry.screen_time ?? "-",
          entry.wellness_score ?? "-",
          entry.fused_emotion || "-"
        ];
        if (includeJournal) row.push(entry.journal_text || "-");
        return row;
      }),
      columnStyles: includeJournal ? { 6: { cellWidth: 70 } } : {}
    });

    const pages = doc.getNumberOfPages();
    for (let page = 1; page <= pages; page++) {
      doc.setPage(page);
      doc.setFontSize(8);
      doc.text(NOTE, 14, 290);
    }

    doc.save("mindpulse-report.pdf");
  }

  return (
    <div className="card" style={{ marginBottom: 32 }}>
      <h3>Wellness Report</h3>
      <p>Download a summary that you can choose to share with a therapist.</p>

      <p>
        From <input type="date" value={from} onChange={e => setFrom(e.target.value)} />
        {" "}To <input type="date" value={to} onChange={e => setTo(e.target.value)} />
      </p>

      <p>
        <label>
          <input type="checkbox" checked={includeJournal} onChange={e => setIncludeJournal(e.target.checked)} />
          {" "}Include my journal entries
        </label>
      </p>

      <p>
        <label>
          <input type="checkbox" checked={includeChat} onChange={e => setIncludeChat(e.target.checked)} />
          {" "}Include topics from my chats (not the messages themselves)
        </label>
      </p>

      <p>
        <label>
          <input type="checkbox" checked={consent} onChange={e => setConsent(e.target.checked)} />
          {" "}I understand this file contains personal wellness data.
        </label>
      </p>

      <button className="primary-button" onClick={downloadReport} disabled={!consent}>
        Download PDF
      </button>

      {message && <p className="error-message">{message}</p>}
    </div>
  );
}

export default ReportCard;