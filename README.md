VocalPDF - Integrated GUI backend

Run:

1. Create a Python venv:
   python -m venv .venv
   .venv\Scripts\activate   (Windows) OR source .venv/bin/activate (Unix)

2. Install dependencies:
   pip install -r requirements.txt

3. Install ffmpeg on your system (pydub needs it):
   - Windows: download ffmpeg and add to PATH
   - Ubuntu: sudo apt install ffmpeg
   - macOS: brew install ffmpeg

4. Start server:
   uvicorn main:app --reload

5. Open in browser: http://127.0.0.1:8000

Notes:
- Uses gTTS (internet required) for TTS. For production consider a cloud TTS service.
- SpeechRecognition uses Google Web Speech API (no key) — may be rate-limited.
