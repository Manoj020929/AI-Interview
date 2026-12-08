"""Small web server: serves the interview page and issues LiveKit join tokens."""
import json
import os
import uuid
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from livekit import api
from pydantic import BaseModel

load_dotenv()
app = FastAPI()


class JoinRequest(BaseModel):
    name: str = "Candidate"
    role: str = "Software Engineer"
    level: str = "mid"
    topics: str = "data structures, APIs, databases, system design"
    minutes: int = 15
    code: str = ""


@app.get("/")
async def index():
    return FileResponse(Path(__file__).parent / "index.html")


@app.post("/token")
async def token(req: JoinRequest):
    # Optional access code: set ACCESS_CODE in the environment to require it.
    required = os.getenv("ACCESS_CODE", "")
    if required and req.code != required:
        raise HTTPException(status_code=403, detail="Wrong access code")
    room = f"interview-{uuid.uuid4().hex[:8]}"
    identity = f"candidate-{uuid.uuid4().hex[:6]}"
    jwt = (
        api.AccessToken(os.environ["LIVEKIT_API_KEY"], os.environ["LIVEKIT_API_SECRET"])
        .with_identity(identity)
        .with_name(req.name)
        .with_metadata(json.dumps(req.model_dump(exclude={"code"})))
        .with_grants(api.VideoGrants(room_join=True, room=room))
        .to_jwt()
    )
    return {"token": jwt, "url": os.environ["LIVEKIT_URL"]}
