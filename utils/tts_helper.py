# pdf to audio (english only, female voice fixed)

import os
import uuid
from pathlib import Path

import pdfplumber
from gtts import gTTS
from pydub import AudioSegment, effects

BASE_DIR = os.path.dirname(os.path.dirname(__file__))


def extract_text_from_pdf(pdf_path: str) -> str:
    # read every page, ignore empty/null
    pages = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            t = page.extract_text() or ""
            if t.strip():
                pages.append(t)
    return "\n".join(pages)


def _chunks_for_tts(text: str, maxlen: int = 3600):
    # split text into safe chunks for gTTS
    buf = ""
    for para in text.split("\n"):
        candidate = (buf + "\n" + para).strip() if buf else para
        if len(candidate) > maxlen:
            if buf:
                yield buf
            buf = para
        else:
            buf = candidate
    if buf.strip():
        yield buf


def change_speed(sound: AudioSegment, speed: str) -> AudioSegment:
    # basic speed control: slow/normal/fast
    if speed == "slow":
        factor = 0.85
    elif speed == "fast":
        factor = 1.25
    else:
        factor = 1.0
    new_rate = int(sound.frame_rate * factor)
    return sound._spawn(sound.raw_data, overrides={"frame_rate": new_rate}).set_frame_rate(sound.frame_rate)


def text_to_speech(pdf_path: str, language: str = "en", voice: str = "female", speed: str = "normal") -> str:
    # language locked to english; voice locked to female
    _ = language
    voice = "female"

    # grab text
    text = extract_text_from_pdf(pdf_path)
    if not text.strip():
        raise ValueError("No text found in the PDF.")

    # output path + temp parts
    out_name = f"{uuid.uuid4().hex}.mp3"
    out_path = os.path.join(BASE_DIR, "static", "audio", out_name)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)

    temp_files = []
    try:
        # synth chunks to temp files
        for i, chunk in enumerate(_chunks_for_tts(text)):
            tts = gTTS(text=chunk, lang="en", slow=False)
            tmp = f"{out_path}.part{i}"
            tts.save(tmp)
            temp_files.append(tmp)

        # stitch and light processing
        mix = AudioSegment.silent(duration=0)
        for tmp in temp_files:
            mix += AudioSegment.from_file(tmp)

        mix = change_speed(mix, speed)
        mix = effects.normalize(mix)
        mix.export(out_path, format="mp3")
    finally:
        # cleanup temp files
        for tmp in temp_files:
            try:
                os.remove(tmp)
            except Exception:
                pass

    return out_path
