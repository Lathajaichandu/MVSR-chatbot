import React, { useState, useEffect, useRef } from "react";
import axios from "axios";
import "./App.css";

const SUGGESTIONS = [
  "When was MVSR established?",
  "CSE department details",
  "Placement companies list",
  "Fee structure for BE",
  "NAAC grade of MVSR",
  "Hostel facilities",
  "Contact details",
  "NBA accredited courses",
];

function formatTime(iso) {
  const d = new Date(iso);
  return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

export default function App() {
  const [messages, setMessages]   = useState([]);
  const [input, setInput]         = useState("");
  const [loading, setLoading]     = useState(false);
  const [status, setStatus]       = useState("checking");
  const [savedBadge, setSavedBadge] = useState(false);
  const bottomRef                 = useRef(null);
  const inputRef                  = useRef(null);

  // Health check on mount
  useEffect(() => {
    axios.get("/api/health")
      .then(r => setStatus(r.data.ollama ? "online" : "offline"))
      .catch(() => setStatus("offline"));

    // Welcome message
    setMessages([{
      role: "bot",
      content: "Hello! Welcome to MVSR Engineering College's official assistant. I can help you with information about departments, admissions, placements, fees, facilities, and more.\n\nWhat would you like to know?",
      timestamp: new Date().toISOString(),
    }]);
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const sendMessage = async (text) => {
    const msg = (text || input).trim();
    if (!msg || loading) return;
    setInput("");

    const userMsg = { role: "user", content: msg, timestamp: new Date().toISOString() };
    const history = messages.map(m => ({ role: m.role === "bot" ? "assistant" : "user", content: m.content }));

    setMessages(prev => [...prev, userMsg]);
    setLoading(true);

    try {
      const res = await axios.post("/api/chat", { message: msg, history });
      const botMsg = {
        role: "bot",
        content: res.data.response,
        timestamp: res.data.timestamp,
      };
      setMessages(prev => [...prev, botMsg]);
      if (res.data.saved) {
        setSavedBadge(true);
        setTimeout(() => setSavedBadge(false), 3000);
      }
    } catch (err) {
      setMessages(prev => [...prev, {
        role: "bot",
        content: err.response?.data?.error || "Something went wrong. Please try again.",
        timestamp: new Date().toISOString(),
        isError: true,
      }]);
    } finally {
      setLoading(false);
      inputRef.current?.focus();
    }
  };

  const handleKey = (e) => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendMessage(); }
  };

  return (
    <div className="app">
      {/* Header */}
      <header className="header">
        <div className="header-left">
          <div className="avatar">🎓</div>
          <div>
            <div className="header-title">MVSR Assistant</div>
            <div className="header-sub">
              <span className={`dot ${status === "online" ? "online" : "offline"}`}></span>
              {status === "online" ? "Online · Llama 3.2" : status === "checking" ? "Connecting..." : "Ollama offline"}
            </div>
          </div>
        </div>
        {savedBadge && <div className="saved-badge">✓ Info saved</div>}
      </header>

      {/* Messages */}
      <main className="messages">
        {messages.map((m, i) => (
          <div key={i} className={`msg-wrap ${m.role}`}>
            {m.role === "bot" && <div className="bot-avatar">🎓</div>}
            <div className="msg-inner">
              <div className={`bubble ${m.role} ${m.isError ? "error" : ""}`}>
                {m.content.split("\n").map((line, j) => (
                  <span key={j}>{line}{j < m.content.split("\n").length - 1 && <br/>}</span>
                ))}
              </div>
              <div className="ts">{formatTime(m.timestamp)}</div>
            </div>
          </div>
        ))}

        {/* Typing indicator */}
        {loading && (
          <div className="msg-wrap bot">
            <div className="bot-avatar">🎓</div>
            <div className="bubble bot typing">
              <span></span><span></span><span></span>
            </div>
          </div>
        )}

        {/* Suggestions — show only at start */}
        {messages.length === 1 && !loading && (
          <div className="suggestions">
            {SUGGESTIONS.map((s, i) => (
              <button key={i} className="sug-btn" onClick={() => sendMessage(s)}>{s}</button>
            ))}
          </div>
        )}

        <div ref={bottomRef} />
      </main>

      {/* Input */}
      <footer className="input-area">
        <textarea
          ref={inputRef}
          className="input-box"
          placeholder="Ask anything about MVSR..."
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={handleKey}
          rows={1}
        />
        <button
          className={`send-btn ${loading || !input.trim() ? "disabled" : ""}`}
          onClick={() => sendMessage()}
          disabled={loading || !input.trim()}
          aria-label="Send"
        >
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <line x1="22" y1="2" x2="11" y2="13"/>
            <polygon points="22 2 15 22 11 13 2 9 22 2"/>
          </svg>
        </button>
      </footer>
    </div>
  );
}
