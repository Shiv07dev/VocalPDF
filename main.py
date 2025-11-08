from __future__ import annotations

import datetime
import uuid
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, Form, Request, HTTPException
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware

from utils.file_utils import save_file, save_history, get_history, clear_history
from utils.tts_helper import text_to_speech
from utils.speech_helper import speech_to_text

# basic app setup
app = FastAPI(title="VocalPDF - Integrated GUI")

# open CORS for now (can restrict later)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)

# dirs we use
BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
PDF_DIR = STATIC_DIR / "pdfs"
AUDIO_DIR = STATIC_DIR / "audio"
HISTORY_DIR = BASE_DIR / "history"
HISTORY_FILE = HISTORY_DIR / "conversions.json"

# make sure folders exist on first run
for p in (STATIC_DIR, PDF_DIR, AUDIO_DIR, HISTORY_DIR):
    p.mkdir(parents=True, exist_ok=True)

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


def utc_now_iso() -> str:
    # handy utc timestamp
    return datetime.datetime.utcnow().isoformat() + "Z"


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    # show history on home page
    history = get_history(str(HISTORY_FILE))
    return templates.TemplateResponse("index.html", {"request": request, "history": history})


@app.post("/pdf-to-audio/")
async def pdf_to_audio(
    file: UploadFile = File(...),
    language: str = Form("en"),
    voice: str = Form("female"),
    speed: str = Form("normal"),
):
    # only english right now
    if language.lower() != "en":
        return JSONResponse({"status": "coming_soon", "message": "Only English is available right now."})
    # voice locked to female (requirement)
    voice = "female"

    # basic file type check
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Please upload a .pdf file.")

    try:
        # save upload and convert
        saved_pdf = save_file(file, str(PDF_DIR))
        out_mp3 = text_to_speech(saved_pdf, language="en", voice=voice, speed=speed)

        # log to history
        record = {
            "id": str(uuid.uuid4()),
            "type": "pdf-to-audio",
            "input_file": Path(saved_pdf).name,
            "output_file": Path(out_mp3).name,
            "language": "en",
            "voice": voice,
            "speed": speed,
            "timestamp": utc_now_iso(),
        }
        save_history(record, str(HISTORY_FILE))

        return JSONResponse({"status": "success", "audio_file": f"/static/audio/{Path(out_mp3).name}", "record": record})
    except Exception as e:
        # surface error message (good enough for student project)
        raise HTTPException(status_code=500, detail=f"pdf_to_audio failed: {e}")


@app.post("/speech-to-pdf/")
async def speech_to_pdf(file: UploadFile = File(...), language: str = Form("en")):
    # only english here as well
    if language.lower() != "en":
        return JSONResponse({"status": "coming_soon", "message": "Speech-to-PDF supports English only for now."})

    # allow common audio types
    allowed = (".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac")
    if not file.filename.lower().endswith(allowed):
        raise HTTPException(status_code=400, detail=f"Upload audio: {', '.join(allowed)}")

    try:
        # store audio then transcribe → formatted pdf
        saved_audio = save_file(file, str(AUDIO_DIR))
        out_pdf = speech_to_text(saved_audio, language="en")

        # add to history
        record = {
            "id": str(uuid.uuid4()),
            "type": "speech-to-pdf",
            "input_file": Path(saved_audio).name,
            "output_file": Path(out_pdf).name,
            "language": "en",
            "timestamp": utc_now_iso(),
        }
        save_history(record, str(HISTORY_FILE))

        return JSONResponse({"status": "success", "pdf_file": f"/static/pdfs/{Path(out_pdf).name}", "record": record})
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"speech_to_pdf failed: {e}")


@app.get("/history/")
def history():
    # return latest 200 (handled inside)
    return get_history(str(HISTORY_FILE))


@app.delete("/clear-history/")
def clear():
    # wipe history file
    clear_history(str(HISTORY_FILE))
    return {"status": "cleared"}
