# speech to text -> clean PDF (english only for now)

import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Iterable

from pydub import AudioSegment
import speech_recognition as sr

# pdf formatting libs
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak

BASE_DIR = os.path.dirname(os.path.dirname(__file__))


def ensure_wav(path: str) -> str:
    # convert to wav if compressed (recognition is happier)
    ext = os.path.splitext(path)[1].lower()
    if ext in (".mp3", ".m4a", ".aac", ".flac", ".ogg"):
        wav_path = path.rsplit(".", 1)[0] + ".wav"
        AudioSegment.from_file(path).export(wav_path, format="wav")
        return wav_path
    return path


def _transcribe_en(audio_path: str) -> str:
    # google web speech (simple + fine for demo)
    r = sr.Recognizer()
    with sr.AudioFile(audio_path) as source:
        audio = r.record(source)
    try:
        return r.recognize_google(audio, language="en-US")
    except sr.UnknownValueError:
        return "Could not recognize speech."
    except sr.RequestError as e:
        return f"Recognition request failed: {e}"


def _split_paragraphs(text: str) -> Iterable[str]:
    # prefer blank-line splits; fallback to big chunks
    raw = [p.strip() for p in text.replace("\r\n", "\n").split("\n\n")]
    paras = [p for p in raw if p]
    if paras:
        return paras

    block = text.strip()
    step = 800
    return [block[i:i + step] for i in range(0, len(block), step)]


def _make_pdf(transcript: str, out_path: str) -> str:
    # simple formatted pdf with header, timestamp, justified text
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    def page_num(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 9)
        canvas.drawRightString(doc.pagesize[0] - 1.5 * cm, 1.2 * cm, f"Page {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(
        str(out),
        pagesize=A4,
        leftMargin=2.2 * cm,
        rightMargin=2.2 * cm,
        topMargin=2.2 * cm,
        bottomMargin=2.0 * cm,
        title="Speech to PDF Transcript",
        author="VocalPDF",
    )

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="BodyJustify", parent=styles["BodyText"], alignment=TA_JUSTIFY, fontSize=11, leading=15))
    styles.add(ParagraphStyle(name="Meta", parent=styles["BodyText"], fontSize=9, textColor="#555"))

    parts = []
    parts.append(Paragraph("Speech to PDF Transcript", styles["Heading1"]))
    parts.append(Paragraph(datetime.utcnow().strftime("Generated on %Y-%m-%d %H:%M UTC"), styles["Meta"]))
    parts.append(Spacer(1, 12))

    for p in _split_paragraphs(transcript):
        parts.append(Paragraph(p, styles["BodyJustify"]))
        parts.append(Spacer(1, 8))
        if len(p) > 2500:
            parts.append(PageBreak())

    doc.build(parts, onFirstPage=page_num, onLaterPages=page_num)
    return str(out)


def speech_to_text(audio_path: str, language: str = "en") -> str:
    # english only here (param kept for compatibility)
    _ = language

    wav = ensure_wav(audio_path)
    text = _transcribe_en(wav)

    # write the formatted pdf
    pdf_name = f"{uuid.uuid4().hex}.pdf"
    pdf_path = os.path.join(BASE_DIR, "static", "pdfs", pdf_name)
    return _make_pdf(text, pdf_path)
