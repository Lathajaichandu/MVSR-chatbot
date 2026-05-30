# MVSR Chatbot — Setup Guide

## Folder Structure
```
mvsr-chatbot/
├── backend/
│   ├── app.py
│   └── requirements.txt
├── frontend/
│   ├── public/index.html
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   └── index.js
│   └── package.json
└── data/
    └── mvsr_clean_dataset.json
```

---

## Step 1 — Ollama ready cheyyandi
Ollama already installed — idi run cheyyandi:
```bash
ollama pull llama3.2
```
(~2GB download — one time only)

---

## Step 2 — Backend setup
```bash
cd mvsr-chatbot/backend
pip install -r requirements.txt
python app.py
```
Backend starts at: http://localhost:5000

---

## Step 3 — Frontend setup (new terminal)
```bash
cd mvsr-chatbot/frontend
npm install
npm start
```
Frontend opens at: http://localhost:3000

---

## Step 4 — Test cheyyandi
Browser lo http://localhost:3000 open cheyyandi.

---

## Dynamic Data Feature
User "TCS 2024 lo 45 students place chesindi" type chesthe:
- Auto detect avutundi
- SQLite db lo save avutundi
- Future users ki aa info return chestundi

Dynamic data check cheyyataniki:
http://localhost:5000/api/dynamic

---

## Troubleshooting
- Ollama not running → `ollama serve` run cheyyandi (new terminal lo)
- Port 5000 busy → backend/app.py lo port=5001 cheyyi
- Port 3000 busy → npm start chesthe auto ask chestundi different port ki
