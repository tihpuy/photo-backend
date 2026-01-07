from fastapi import FastAPI, UploadFile, File, Header, HTTPException
from fastapi.responses import JSONResponse
from pathlib import Path
import shutil
import os
from datetime import datetime

app = FastAPI()

# =========================
# Configuration
# =========================

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

SYNC_TOKEN = os.getenv("SYNC_TOKEN")  # set in Render environment variables

# In-memory store (Render-safe for now)
SPOTS_CACHE = []

# =========================
# Health Check
# =========================

@app.get("/health")
def health():
    return {
        "status": "ok",
        "time": datetime.utcnow().isoformat()
    }

# =========================
# File Upload (Persistent)
# =========================

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    dest = UPLOAD_DIR / file.filename
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)

    return {
        "filename": file.filename,
        "path": str(dest),
        "size": dest.stat().st_size
    }

# =========================
# Pi → Cloud Sync Endpoint
# =========================

@app.post("/sync/spots")
def sync_spots(
    payload: dict,
    x_sync_token: str | None = Header(default=None)
):
    if SYNC_TOKEN and x_sync_token != SYNC_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid sync token")

    spots = payload.get("spots", [])
    if not isinstance(spots, list):
        raise HTTPException(status_code=400, detail="spots must be a list")

    global SPOTS_CACHE
    SPOTS_CACHE = spots

    return {
        "ok": True,
        "spots_received": len(spots),
        "synced_at": datetime.utcnow().isoformat()
    }

# =========================
# Photo Advice (iPhone App)
# =========================

@app.post("/photo-advice")
def photo_advice(payload: dict):
    if not SPOTS_CACHE:
        return {
            "input": payload,
            "spots_available": 0,
            "ranked_spots": [],
            "note": "No precomputed spots yet. Pi has not synced.",
            "server_time": datetime.utcnow().isoformat()
        }

    return {
        "input": payload,
        "spots_available": len(SPOTS_CACHE),
        "ranked_spots": SPOTS_CACHE[: payload.get("max_spots", 5)],
        "server_time": datetime.utcnow().isoformat()
    }
