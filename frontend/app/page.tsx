"use client";

import { useEffect, useRef, useState } from "react";

type FormFields = {
  name: string;
  age: string;
  address: string;
  email: string;
  phone: string;
};

const EMPTY_FIELDS: FormFields = {
  name: "",
  age: "",
  address: "",
  email: "",
  phone: "",
};

const LANGUAGES = [
  { code: "hi-IN", label: "हिन्दी (Hindi)" },
  { code: "gu-IN", label: "ગુજરાતી (Gujarati)" },
  { code: "mr-IN", label: "मराठी (Marathi)" },
  { code: "ta-IN", label: "தமிழ் (Tamil)" },
  { code: "bn-IN", label: "বাংলা (Bengali)" },
  { code: "en-IN", label: "English (India)" },
];

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

export default function Home() {
  const [language, setLanguage] = useState(LANGUAGES[0].code);
  const [listening, setListening] = useState(false);
  const [transcript, setTranscript] = useState("");
  const [fields, setFields] = useState<FormFields>(EMPTY_FIELDS);
  const [extracting, setExtracting] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [error, setError] = useState("");
  const recognitionRef = useRef<any>(null);

  useEffect(() => {
    const SpeechRecognition =
      (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRecognition) return;

    const recognition = new SpeechRecognition();
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.lang = language;

    recognition.onresult = (event: any) => {
      const currentTranscript = Array.from(event.results as any)
        .map((result: any) => result[0]?.transcript || "")
        .join(" ")
        .replace(/\s+/g, " ")
        .trim();
      setTranscript(currentTranscript);
    };

    recognition.onerror = (e: any) => {
      setError(`Mic error: ${e.error}`);
      setListening(false);
    };

    recognition.onend = () => setListening(false);

    recognitionRef.current = recognition;
  }, [language]);

  const toggleListening = () => {
    setError("");
    const recognition = recognitionRef.current;
    if (!recognition) {
      setError("Speech recognition isn't supported in this browser. Try Chrome.");
      return;
    }
    if (listening) {
      recognition.stop();
      setListening(false);
    } else {
      setTranscript("");
      recognition.lang = language;
      recognition.start();
      setListening(true);
    }
  };

  const extractFields = async () => {
    if (!transcript.trim()) {
      setError("Pehle kuch bol ke transcript generate karo.");
      return;
    }
    setExtracting(true);
    setError("");
    try {
      const res = await fetch(`${API_BASE}/api/extract`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: transcript, language }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || `Extraction failed (${res.status})`);
      setFields((prev) => ({ ...prev, ...data }));
    } catch (e: any) {
      setError(e.message || "Extraction failed");
    } finally {
      setExtracting(false);
    }
  };

  const handleFieldChange = (key: keyof FormFields, value: string) => {
    setFields((prev) => ({ ...prev, [key]: value }));
  };

  const handleSubmit = async () => {
    setError("");
    if (process.env.NEXT_PUBLIC_SUBMISSIONS_ENABLED !== "true") {
      setError("Submissions are disabled in this public demo. Please use sample details only.");
      return;
    }
    if (!fields.name.trim() && !fields.email.trim() && !fields.phone.trim()) {
      setError("Add at least a name, email, or phone number before submitting.");
      return;
    }
    setSubmitting(true);
    try {
      const res = await fetch(`${API_BASE}/api/submit`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(fields),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || `Submission failed (${res.status})`);
      setSubmitted(true);
    } catch (e: any) {
      setError(e.message || "Submit failed");
    } finally {
      setSubmitting(false);
    }
  };

  const resetAll = () => {
    if (listening) recognitionRef.current?.stop();
    setListening(false);
    setTranscript("");
    setFields(EMPTY_FIELDS);
    setSubmitted(false);
    setError("");
  };

  return (
    <main className="min-h-screen bg-[#F5F6FB] flex items-center justify-center p-6">
      <div className="w-full max-w-3xl bg-navy rounded-2xl shadow-xl overflow-hidden">
        <div className="p-8 text-white">
          <p className="text-orange text-sm font-bold tracking-widest">
            VAANIFORM · PROTOTYPE
          </p>
          <h1 className="text-3xl font-bold mt-2">Voice-Based Form Filling</h1>
          <p className="text-ice mt-1">
            Bolo apni bhasha me — form khud bhar jaayega.
          </p>
          <p className="mt-3 rounded-lg border border-amber-300/30 bg-amber-300/10 px-3 py-2 text-xs text-amber-100">
            Public demo: AI extraction needs a configured service key. Submissions are disabled; use sample details only.
          </p>

          <div className="mt-6 flex flex-wrap items-center gap-3">
            <select
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
              className="bg-navy2 border border-white/20 text-white rounded-lg px-3 py-2 text-sm"
            >
              {LANGUAGES.map((l) => (
                <option key={l.code} value={l.code}>
                  {l.label}
                </option>
              ))}
            </select>

            <button
              onClick={toggleListening}
              className={`px-5 py-2 rounded-full font-semibold text-sm transition ${
                listening ? "bg-red-500 text-white" : "bg-orange text-navy"
              }`}
            >
              {listening ? "● Listening... (tap to stop)" : "🎙 Tap to Speak"}
            </button>

            <button
              onClick={extractFields}
              disabled={extracting}
              className="px-5 py-2 rounded-full font-semibold text-sm bg-white/10 text-white border border-white/20 disabled:opacity-50"
            >
              {extracting ? "Extracting..." : "Extract Fields →"}
            </button>
          </div>

          {transcript && (
            <div className="mt-4 bg-navy2 rounded-lg p-3 text-sm text-ice border border-white/10">
              <p className="text-xs text-white/40 mb-1">Transcript:</p>
              {transcript}
            </div>
          )}

          {error && <p className="mt-3 text-red-300 text-sm">{error}</p>}
        </div>

        <div className="bg-white p-8">
          <h2 className="text-navy font-bold text-lg mb-4">Review &amp; Confirm</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {(Object.keys(EMPTY_FIELDS) as (keyof FormFields)[]).map((key) => (
              <div key={key}>
                <label className="text-xs font-semibold text-gray-500 uppercase">
                  {key}
                </label>
                <input
                  value={fields[key]}
                  onChange={(e) => handleFieldChange(key, e.target.value)}
                  className="w-full mt-1 border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-orange"
                  placeholder={`Enter ${key}`}
                />
              </div>
            ))}
          </div>

          <div className="mt-6 flex gap-3">
            <button
              onClick={handleSubmit}
              disabled={submitting}
              className="px-6 py-2 rounded-full bg-orange text-navy font-semibold text-sm disabled:opacity-50"
            >
              {submitting ? "Submitting..." : "Submit Form"}
            </button>
            <button
              onClick={resetAll}
              className="px-6 py-2 rounded-full bg-gray-100 text-gray-600 font-semibold text-sm"
            >
              Reset
            </button>
          </div>

          {submitted && (
            <p className="mt-4 text-green-600 text-sm font-semibold">
              ✅ Form submitted successfully!
            </p>
          )}
        </div>
      </div>
    </main>
  );
}
