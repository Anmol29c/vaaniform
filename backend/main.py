import os
import json
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    print("WARNING: GEMINI_API_KEY not set. Add it to backend/.env before demoing /api/extract.")

genai.configure(api_key=GEMINI_API_KEY or "")

app = FastAPI(title="VaaniForm API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

FIELDS = ["name", "age", "address", "email", "phone"]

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
- Normalize spoken numbers where confidently identifiable (e.g. "do sau chalees" -> "240").
- Respond with ONLY valid JSON, no markdown code fences, no explanation. Example shape:
{"name": "", "age": "", "address": "", "email": "", "phone": ""}

Transcript:
"""


class ExtractRequest(BaseModel):
    text: str
    language: Optional[str] = None


class ExtractResponse(BaseModel):
    name: str = ""
    age: str = ""
    address: str = ""
    email: str = ""
    phone: str = ""


class SubmitRequest(BaseModel):
    name: str
    age: str
    address: str
    email: str
    phone: str


SUBMISSIONS_FILE = os.path.join(os.path.dirname(__file__), "submissions.json")


def _load_submissions():
    if not os.path.exists(SUBMISSIONS_FILE):
        return []
    with open(SUBMISSIONS_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []


def _save_submissions(data):
    with open(SUBMISSIONS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


@app.get("/")
def root():
    return {"status": "ok", "service": "VaaniForm API"}


@app.post("/api/extract", response_model=ExtractResponse)
def extract_fields(payload: ExtractRequest):
    if not GEMINI_API_KEY:
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY not configured on server")
    if not payload.text or not payload.text.strip():
        raise HTTPException(status_code=400, detail="No transcript text provided")

    model = genai.GenerativeModel("gemini-3.6-flash")
    prompt = EXTRACTION_PROMPT + payload.text.strip()

    try:
        response = model.generate_content(prompt)
        raw = (response.text or "").strip()
        if raw.startswith("```"):
            raw = raw.strip("`")
            if raw.lower().startswith("json"):
                raw = raw[4:]
        data = json.loads(raw)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Extraction failed: {e}")

    result = {field: str(data.get(field, "") or "") for field in FIELDS}
    return result


@app.post("/api/submit")
def submit_form(payload: SubmitRequest):
    submissions = _load_submissions()
    submissions.append(payload.dict())
    _save_submissions(submissions)
    return {"status": "success", "total_submissions": len(submissions)}


@app.get("/api/submissions")
def get_submissions():
    return {"submissions": _load_submissions()}
