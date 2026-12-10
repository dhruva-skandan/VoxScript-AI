import asyncio
import logging
from pathlib import Path
from typing import Optional, Literal

import numpy as np
from fastapi import Depends, FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from . import stt
from .db import SessionLocal, Transcription, init_db

log = logging.getLogger("voxscript")
app = FastAPI(title="VoxScript")
STATIC = Path(__file__).resolve().parent.parent / "static"

SAMPLE_RATE = 16000
PARTIAL_EVERY_S = 8.0     # how often to refresh the live draft
SILENCE_END_S = 2.0       # pause that closes an utterance
MAX_UTTERANCE_S = 20      # force-close very long utterances
SPEECH_RMS = 350           # int16 RMS above this counts as speech


@app.on_event("startup")
async def startup():
    init_db()
    await asyncio.to_thread(stt.get_model)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------- CRUD ----------
class TranscriptionIn(BaseModel):
    text: str = Field(min_length=1, max_length=20000)
    language: Literal["auto", "en", "hi", "manual"] = "auto"


class TranscriptionUpdate(BaseModel):
    text: str = Field(min_length=1, max_length=20000)


@app.get("/api/transcriptions")
def list_items(q: Optional[str] = None, limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0),
               db: Session = Depends(get_db)):
    stmt = select(Transcription)
    count = select(func.count()).select_from(Transcription)
    if q:
        stmt = stmt.where(Transcription.text.ilike(f"%{q}%"))
        count = count.where(Transcription.text.ilike(f"%{q}%"))
    rows = db.scalars(stmt.order_by(Transcription.id.desc()).limit(limit).offset(offset)).all()
    return {"total": db.scalar(count), "items": [r.to_dict() for r in rows]}


@app.post("/api/transcriptions", status_code=201)
def create_item(body: TranscriptionIn, db: Session = Depends(get_db)):
    if not body.text.strip():
        raise HTTPException(422, "Text cannot be blank")
    row = Transcription(text=body.text.strip(), language=body.language)
    db.add(row); db.commit()
    return row.to_dict()


@app.get("/api/transcriptions/{item_id}")
def get_item(item_id: int, db: Session = Depends(get_db)):
    row = db.get(Transcription, item_id)
    if not row:
        raise HTTPException(404, "Transcription not found")
    return row.to_dict()


@app.put("/api/transcriptions/{item_id}")
def update_item(item_id: int, body: TranscriptionUpdate, db: Session = Depends(get_db)):
    row = db.get(Transcription, item_id)
    if not row:
        raise HTTPException(404, "Transcription not found")
    if not body.text.strip():
        raise HTTPException(422, "Text cannot be blank")
    row.text = body.text.strip()
    db.commit()
    return row.to_dict()


@app.delete("/api/transcriptions/{item_id}", status_code=204)
def delete_item(item_id: int, db: Session = Depends(get_db)):
    row = db.get(Transcription, item_id)
    if not row:
        raise HTTPException(404, "Transcription not found")
    db.delete(row); db.commit()


# ---------- Real-time transcription ----------
def _rms(chunk: bytes) -> float:
    a = np.frombuffer(chunk, dtype=np.int16)
    return float(np.sqrt(np.mean(a.astype(np.float32) ** 2))) if a.size else 0.0


@app.websocket("/ws/transcribe")
async def ws_transcribe(ws: WebSocket, language: str = "auto"):
    """Client streams 16 kHz mono int16 PCM. Server replies with
    {type: partial|final, text, language, id?} messages."""
    await ws.accept()
    if language not in ("auto", "en", "hi"):
        await ws.close(code=1008)
        return
    loop = asyncio.get_running_loop()
    buf = bytearray()
    heard_speech = False
    silence_s = 0.0
    since_partial = 0.0

    async def run(pcm):
        return await loop.run_in_executor(None, stt.transcribe, bytes(pcm), language)

    async def finalize():
        nonlocal buf, heard_speech, silence_s, since_partial
        had_speech = heard_speech
        pcm, buf = bytes(buf), bytearray()
        heard_speech, silence_s, since_partial = False, 0.0, 0.0
        if not had_speech or len(pcm) < SAMPLE_RATE * 0.6 * 2:
            return
        try:
            text, lang = await run(pcm)
        except Exception:
            log.exception("final transcription inference failed")
            await ws.send_json({"type": "error", "text": "Transcription failed. Please record again."})
            return
        if not text:
            return
        with SessionLocal() as db:
            row = Transcription(text=text, language=lang, duration_sec=len(pcm) / 2 / SAMPLE_RATE)
            db.add(row); db.commit()
            payload = row.to_dict()
        await ws.send_json({"type": "final", "text": text, "language": lang, "item": payload})

    try:
        while True:
            msg = await ws.receive()
            if msg.get("type") == "websocket.disconnect":
                break
            if msg.get("text") == "flush":          # user pressed stop
                await finalize()
                await ws.send_json({"type": "done"})
                await ws.close()
                return
            chunk = msg.get("bytes")
            if not chunk:
                continue
            dur = len(chunk) / 2 / SAMPLE_RATE
            if len(chunk) % 2:
                continue
            if _rms(chunk) > SPEECH_RMS:
                heard_speech, silence_s = True, 0.0
            else:
                silence_s += dur
            if not heard_speech:                    # ignore leading silence
                continue
            buf.extend(chunk)
            since_partial += dur
            seconds = len(buf) / 2 / SAMPLE_RATE

            if silence_s >= SILENCE_END_S or seconds >= MAX_UTTERANCE_S:
                await finalize()
            elif since_partial >= PARTIAL_EVERY_S:
                since_partial = 0.0
                text, lang = await run(buf)
                if text:
                    await ws.send_json({"type": "partial", "text": text, "language": lang})
    except WebSocketDisconnect:
        pass
    except Exception:
        log.exception("transcription socket failed")
        try:
            await ws.send_json({"type": "error", "text": "Transcription failed. Check server logs."})
            await ws.close(code=1011)
        except Exception:
            pass


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")
