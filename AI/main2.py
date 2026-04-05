import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
import json
import tempfile
from typing import List

from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel

import whisper
from groq import Groq
import fitz  # PyMuPDF
ffmpeg_path = r"C:\Users\ML\Downloads\ffmpeg-2026-03-26-git-fd9f1e9c52-full_build\ffmpeg-2026-03-26-git-fd9f1e9c52-full_build\bin"
os.environ["PATH"] += os.pathsep + ffmpeg_path
app = FastAPI()

# -----------------------------
# Load Models (once)
# -----------------------------
print("Loading Whisper model...")
whisper_model = whisper.load_model("small")  # change to small/medium if needed
print("Whisper loaded")

groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# -----------------------------
# Request Models
# -----------------------------
class AnalyzeRequest(BaseModel):
    transcript: str


class KeywordRequest(BaseModel):
    text: str


# -----------------------------
# /ai/transcribe
# -----------------------------
@app.post("/ai/transcribe")
async def transcribe(file: UploadFile = File(...)):
    try:
        with tempfile.NamedTemporaryFile(delete=False) as temp:
            temp.write(await file.read())
            temp_path = temp.name

        result = whisper_model.transcribe(temp_path)

        return {
            "success": True,
            "data": {
                "transcript": result["text"]
            }
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# -----------------------------
# /ai/analyze
# -----------------------------
@app.post("/ai/analyze")
async def analyze(req: AnalyzeRequest):
    prompt = f"""
Return ONLY valid JSON.

Analyze the following text and extract:
- summary (short)
- sentiment (positive, neutral, negative, distressed)
- riskLevel (LOW, MEDIUM, HIGH)
- keywords (max 5)

Text:
{req.transcript}
"""

    try:
        response = groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
        )

        content = response.choices[0].message.content
        data = json.loads(content)

        return {"success": True, "data": data}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# -----------------------------
# /ai/extract
# -----------------------------
@app.post("/ai/extract")
async def extract(file: UploadFile = File(...)):
    try:
        with tempfile.NamedTemporaryFile(delete=False) as temp:
            temp.write(await file.read())
            temp_path = temp.name

        text = ""

        # PDF
        if file.filename.lower().endswith(".pdf"):
            doc = fitz.open(temp_path)
            for page in doc:
                text += page.get_text()

        # Image (optional OCR later)
        else:
            text = "Image uploaded. Extract visible text."

        prompt = f"""
Return ONLY valid JSON.

Extract:
- title
- date
- description
- personName

From this document:

{text}
"""

        response = groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
        )

        content = response.choices[0].message.content
        data = json.loads(content)

        return {"success": True, "data": data}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# -----------------------------
# /ai/detect-keywords
# -----------------------------
@app.post("/ai/detect-keywords")
async def detect_keywords(req: KeywordRequest):
    prompt = f"""
Return ONLY valid JSON.

Detect if this text contains emergency or distress keywords.

Return:
{{
  "alert": true/false,
  "matchedKeyword": "...",
  "confidence": 0-1
}}

Text:
{req.text}
"""

    try:
        response = groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
        )

        content = response.choices[0].message.content
        data = json.loads(content)

        return {"success": True, "data": data}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))