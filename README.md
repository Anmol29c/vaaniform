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
5. Public submissions are disabled by default. Enable them only after adding
   durable, access-controlled storage and a clear privacy notice.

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
# configure GEMINI_API_KEY and a private ADMIN_KEY in .env
uvicorn main:app --reload --port 8000
```

Backend now runs at `http://localhost:8000`. Check `/health` for its health
response. Set `FRONTEND_ORIGINS` to a comma-separated allowlist of deployed
frontend origins (for local development, the default allows localhost:3000).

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

- **Backend → Vercel**: deployed as the `backend` FastAPI project.
- **Frontend → Vercel**: deployed as `vaaniform.vercel.app`.
- Set `GEMINI_API_KEY`, `GEMINI_MODEL`, and `FRONTEND_ORIGINS` on the backend,
  and `NEXT_PUBLIC_API_BASE` on the frontend. The AI extraction feature returns
  a configuration message until a Gemini key is supplied.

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


## Security and privacy notes

- Voice transcripts are sent to the configured Gemini provider for extraction.
  Do not speak or submit information you do not want processed by that provider.
- Public form submissions are disabled by default using `ENABLE_SUBMISSIONS=false`.
  Do not enable this flag until durable, access-controlled storage and a privacy
  notice are in place. The current JSON file is not production-grade storage.
- The `GET /api/submissions` endpoint is now admin-protected with the
  `X-Admin-Key` request header. Configure a strong, private `ADMIN_KEY` if you enable submissions;
  without it, the review endpoint remains disabled.
- CORS is restricted by `FRONTEND_ORIGINS`. Do not use a wildcard origin in
  a public deployment.
- Use HTTPS for deployed frontend and backend services. Never commit API keys
  or admin credentials.
