import os
import json
import hmac
from threading import Lock
from typing import Optional

from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    print("WARNING: GEMINI_API_KEY not set. Add it to backend/.env before using /api/extract.")

genai.configure(api_key=GEMINI_API_KEY or "")
app = FastAPI(title="VaaniForm API", version="1.1.0")

allowed_origins = [
    origin.strip()
    for origin in os.getenv(
        "FRONTEND_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "X-Admin-Key"],
)

FIELDS = ["name", "age", "address", "email", "phone"]
SUBMISSIONS_FILE = os.path.join(os.path.dirname(__file__), "submissions.json")
submission_lock = Lock()

EXTRACTION_PROMPT = """You are a form-filling assistant for an Indian voice-based form app.
You will receive a transcript of spoken user input, possibly in Hindi, Gujarati, Marathi,
Tamil, Bengali, or English — code-switching between languages is common and fine.

Extract the following fields if they are present in the transcript:
- name (string)
- age (number, written as a string)
- address (string)
- email (string)
- phone (string, digits only, Indian 10-digit format if identifiable)

Rules:
- Only extract values that are clearly stated. Leave a field as an empty string "" if it was not mentioned.
- Keep names and addresses in a readable form as spoken — do not invent details that were not said.
- Normalize spoken numbers where confidently identifiable.
- Respond with ONLY valid JSON, no markdown code fences, no explanation.
Example shape: {"name": "", "age": "", "address": "", "email": "", "phone": ""}
Transcript:
"""


class ExtractRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    language: Optional[str] = Field(default=None, max_length=12)


class ExtractResponse(BaseModel):
    name: str = ""
    age: str = ""
    address: str = ""
    email: str = ""
    phone: str = ""


class SubmitRequest(BaseModel):
    name: str = Field(default="", max_length=120)
    age: str = Field(default="", max_length=4)
    address: str = Field(default="", max_length=500)
    email: str = Field(default="", max_length=254)
    phone: str = Field(default="", max_length=20)


def _load_submissions():
    if not os.path.exists(SUBMISSIONS_FILE):
        return []
    try:
        with open(SUBMISSIONS_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
        return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []


def _save_submissions(data):
    temp_path = SUBMISSIONS_FILE + ".tmp"
    with open(temp_path, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
    os.replace(temp_path, SUBMISSIONS_FILE)


def _require_admin(x_admin_key: str):
    expected = os.getenv("ADMIN_KEY", "")
    if not expected:
        raise HTTPException(
            status_code=503,
            detail="Submission review is disabled until ADMIN_KEY is configured.",
        )
    if not hmac.compare_digest(x_admin_key or "", expected):
        raise HTTPException(status_code=401, detail="Admin authorization required.")


@app.get("/")
def root():
    return {"status": "ok", "service": "VaaniForm API", "version": "1.1.0"}


@app.get("/health")
def health():
    return {"status": "ok", "service": "vaaniform-api"}


@app.post("/api/extract", response_model=ExtractResponse)
def extract_fields(payload: ExtractRequest):
    if not GEMINI_API_KEY:
        raise HTTPException(status_code=503, detail="AI extraction is not configured.")
    transcript = payload.text.strip()
    if not transcript:
        raise HTTPException(status_code=400, detail="No transcript text provided.")

    try:
        model = genai.GenerativeModel(os.getenv("GEMINI_MODEL", "gemini-1.5-flash"))
        response = model.generate_content(EXTRACTION_PROMPT + transcript)
        raw = (response.text or "").strip()
        if raw.startswith("```"):
            raw = raw.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("Model response must be a JSON object.")
    except Exception:
        raise HTTPException(status_code=502, detail="Extraction failed. Please review the transcript and try again.")

    return {field: str(data.get(field, "") or "")[:500] for field in FIELDS}


@app.post("/api/submit")
def submit_form(payload: SubmitRequest):
    if os.getenv("ENABLE_SUBMISSIONS", "false").lower() != "true":
        raise HTTPException(status_code=503, detail="Submissions are disabled in this public prototype.")
    with submission_lock:
        submissions = _load_submissions()
        submissions.append(payload.dict())
        _save_submissions(submissions)
        total = len(submissions)
    return {"status": "success", "total_submissions": total}


@app.get("/api/submissions")
def get_submissions(x_admin_key: str = Header(default="", alias="X-Admin-Key")):
    _require_admin(x_admin_key)
    with submission_lock:
        return {"submissions": _load_submissions()}
