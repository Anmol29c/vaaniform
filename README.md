# VaaniForm — Voice-Based Form Filling (Prototype)

CS06 — NeuraMorphix HackForge 2026. Speak in a regional language, and the
form fills itself. Built on your existing stack: FastAPI + Next.js + Gemini.

## How it works

1. Browser's built-in Speech Recognition (Web Speech API) transcribes your
   voice live, in the language you pick (Hindi, Gujarati, Marathi, Tamil,
   Bengali, or English). **This part needs no API key or backend call.**
2. The transcript is sent to the FastAPI backend.
3. The backend calls **Gemini** to extract structured fields (name, age,
   address, email, phone) from the raw transcript as JSON.
4. The form auto-fills. User reviews, edits if needed, and submits.
5. Submissions are stored in `backend/submissions.json` (swap for a real DB
   later — Postgres on Railway is a one-line change).

## Prerequisites

- Node.js 18+
- Python 3.10+
- A Gemini API key: https://aistudio.google.com/apikey
- **Use Google Chrome** to demo — Web Speech API works best there and
  supports Indian regional languages out of the box.

## 1. Backend setup

```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# open .env and paste your Gemini key: GEMINI_API_KEY=...
uvicorn main:app --reload --port 8000
```

Backend now runs at `http://localhost:8000`. Test it: open that URL in a
browser, you should see `{"status":"ok","service":"VaaniForm API"}`.

## 2. Frontend setup

```bash
cd frontend
npm install
cp .env.local.example .env.local
npm run dev
```

Open `http://localhost:3000`. Pick a language, tap the mic, speak something
like: *"Mera naam Anmol hai, umar 21 saal, main Ahmedabad me rehta hoon"* —
then hit **Extract Fields**.

## 3. Deploying (matches your existing setup)

- **Backend → Railway**: push `backend/` as its own repo/service, set
  `GEMINI_API_KEY` as an environment variable in Railway's dashboard.
- **Frontend → Vercel**: push `frontend/` as its own repo, set
  `NEXT_PUBLIC_API_BASE` to your deployed Railway URL.

## Demo script (for judges, ~90 seconds)

1. Open the app, select **Hindi**.
2. Tap mic, say: "Mera naam Priya Sharma hai, umar pachees saal, address
   Bhopal Madhya Pradesh, phone number nau nau nau nau nau nau nau nau nau
   nau" (or your own real example, in Hindi).
3. Tap **Extract Fields** — watch fields populate live.
4. Point out: this works for any of the 5+ regional languages via the
   dropdown, no typing required, and it's editable before submit.
5. Mention the real-world angle: hospital OPD intake, govt scheme forms,
   bank KYC — anywhere literacy-in-English is currently a barrier.

## What to build next if you have more time

- Swap `submissions.json` for Postgres (Railway addon).
- Add confidence scores per field (ask Gemini to return them, show a
  "please confirm" badge on low-confidence fields).
- Add a second STT engine (Whisper via backend) as a fallback for browsers
  without Web Speech API support.
- Add a teacher/admin view of past submissions (`/api/submissions` is
  already there to build on).

## Project structure

```
vaaniform/
├── backend/
│   ├── main.py              # FastAPI app + Gemini extraction endpoint
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── app/
    │   ├── layout.tsx
    │   ├── page.tsx          # mic capture + review form UI
    │   └── globals.css
    ├── package.json
    ├── tailwind.config.js
    └── .env.local.example
```
