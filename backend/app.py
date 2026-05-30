import json
import sqlite3
import datetime
import requests
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "llama3.2"
DATA_PATH  = "../data/mvsr_clean_dataset.json"
DB_PATH    = "dynamic_data.db"

# ── Load static dataset ──────────────────────────────────────────
def load_dataset():
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    lines = []
    for intent in data["intents"]:
        if intent["tag"] == "fallback":
            continue
        resp = intent["responses"][0] if intent["responses"] else ""
        lines.append(f"[{intent['tag']}]: {resp}")
    return "\n".join(lines)

STATIC_CONTEXT = load_dataset()
print(f"[✓] Dataset loaded — {len(STATIC_CONTEXT)} chars")

# ── SQLite dynamic data ──────────────────────────────────────────
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS dynamic_data (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            category  TEXT NOT NULL,
            content   TEXT NOT NULL,
            added_by  TEXT DEFAULT 'user',
            timestamp TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()
    print("[✓] Database initialized")

def get_dynamic_context():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT category, content, timestamp FROM dynamic_data ORDER BY timestamp DESC LIMIT 50")
    rows = c.fetchall()
    conn.close()
    if not rows:
        return ""
    lines = [f"[dynamic_{r[0]}] (added {r[2][:10]}): {r[1]}" for r in rows]
    return "\nRECENT UPDATES:\n" + "\n".join(lines)

def save_dynamic_data(category, content):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        "INSERT INTO dynamic_data (category, content) VALUES (?, ?)",
        (category, content)
    )
    conn.commit()
    conn.close()

# ── Detect if user is providing new info ────────────────────────
def detect_new_info(message):
    msg = message.lower()
    triggers = [
        "new placement", "company visited", "recruited", "package",
        "exam date", "result declared", "event on", "fest on",
        "holiday", "schedule changed", "notice:", "update:",
        "announced", "postponed", "cancelled", "new batch"
    ]
    for t in triggers:
        if t in msg:
            return True
    return False

def extract_category(message):
    msg = message.lower()
    if any(w in msg for w in ["placement", "company", "recruit", "package", "job"]):
        return "placement"
    if any(w in msg for w in ["exam", "result", "schedule", "timetable"]):
        return "exam"
    if any(w in msg for w in ["event", "fest", "workshop", "seminar"]):
        return "event"
    if any(w in msg for w in ["holiday", "leave", "off"]):
        return "holiday"
    return "general"

# ── Build system prompt ──────────────────────────────────────────
SYSTEM_PROMPT = """You are the official MVSR Engineering College virtual assistant. 
You answer questions professionally and helpfully using ONLY the college data provided below.

RULES:
- Answer only about MVSR Engineering College
- Be concise, friendly, and professional
- If the answer is in the data, give it confidently
- If not found in data, say "I don't have that information currently. Please contact the college at 040-24240072"
- Never make up information
- Support both English and Telugu-English mixed questions
- For greetings, respond warmly and invite questions

COLLEGE DATA:
{static_context}
{dynamic_context}
"""

# ── Chat endpoint ────────────────────────────────────────────────
@app.route("/api/chat", methods=["POST"])
def chat():
    body    = request.get_json()
    message = body.get("message", "").strip()
    history = body.get("history", [])   # [{role, content}, ...]

    if not message:
        return jsonify({"error": "Empty message"}), 400

    # Check if user is providing new dynamic info
    is_new_info = detect_new_info(message)
    if is_new_info:
        category = extract_category(message)
        save_dynamic_data(category, message)

    # Build full prompt with context
    dynamic_ctx = get_dynamic_context()
    system      = SYSTEM_PROMPT.format(
        static_context=STATIC_CONTEXT,
        dynamic_context=dynamic_ctx
    )

    # Build messages for Ollama
    prompt_parts = [f"SYSTEM: {system}\n"]
    for h in history[-6:]:   # last 6 turns for context
        role    = h.get("role", "user")
        content = h.get("content", "")
        prompt_parts.append(f"{role.upper()}: {content}")
    prompt_parts.append(f"USER: {message}\nASSISTANT:")

    full_prompt = "\n".join(prompt_parts)

    try:
        resp = requests.post(OLLAMA_URL, json={
            "model":  MODEL_NAME,
            "prompt": full_prompt,
            "stream": False,
            "options": {
                "temperature": 0.3,
                "top_p": 0.9,
                "num_predict": 300
            }
        }, timeout=60)

        result      = resp.json()
        answer      = result.get("response", "").strip()
        saved_info  = is_new_info

        return jsonify({
            "response":   answer,
            "saved":      saved_info,
            "model":      MODEL_NAME,
            "timestamp":  datetime.datetime.now().isoformat()
        })

    except requests.exceptions.ConnectionError:
        return jsonify({
            "error": "Ollama not running. Please run: ollama serve"
        }), 503
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ── Get dynamic data ─────────────────────────────────────────────
@app.route("/api/dynamic", methods=["GET"])
def get_dynamic():
    conn = sqlite3.connect(DB_PATH)
    c    = conn.cursor()
    c.execute("SELECT id, category, content, timestamp FROM dynamic_data ORDER BY timestamp DESC")
    rows = c.fetchall()
    conn.close()
    return jsonify([
        {"id": r[0], "category": r[1], "content": r[2], "timestamp": r[3]}
        for r in rows
    ])


# ── Health check ─────────────────────────────────────────────────
@app.route("/api/health", methods=["GET"])
def health():
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=3)
        ollama_ok = r.status_code == 200
    except:
        ollama_ok = False
    return jsonify({
        "status":  "ok",
        "ollama":  ollama_ok,
        "model":   MODEL_NAME
    })


if __name__ == "__main__":
    init_db()
    print("[✓] MVSR Chatbot Backend starting on http://localhost:5000")
    app.run(debug=True, port=5000)
