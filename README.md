# AI Interviewer (voice + avatar)

A web app where an AI avatar interviews you like a real person: it asks one
question at a time, listens, and asks follow-ups. At the end it shows a scored report.

## Stack
- LiveKit Agents: real-time audio/video room
- Groq Whisper: speech-to-text
- Claude: interviewer brain
- Cartesia: text-to-speech
- Beyond Presence: talking avatar

## Setup
1. `python -m venv .venv && source .venv/bin/activate`
2. `pip install -r requirements.txt`
3. `cp .env.example .env` and fill in the keys
4. Download the VAD model once: `python agent.py download-files`

## Run (two terminals)
Terminal 1, the interviewer agent:

    python agent.py dev

Terminal 2, the web server:

    uvicorn server:app --reload --port 8000

Open http://localhost:8000, fill in the role, and press Start Interview.
Use headphones so the avatar does not hear itself.

## Customize
- Interview style and rules: `build_instructions()` in `agent.py`
- Voice: pass a voice to `cartesia.TTS(voice=...)`
- Avatar face: set `BEY_AVATAR_ID` in `.env`
- Model: set `CLAUDE_MODEL` in `.env`

## Not tested yet
This was written without network access, so it has not been run against the live APIs.
If a package version or parameter differs, check the LiveKit Agents docs.
