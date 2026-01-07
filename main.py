from fastapi import FastAPI, UploadFile, File, Header, HTTPException
from fastapi.responses import JSONResponse
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Tuple, List
import shutil
import os

app = FastAPI()

# =========================
# Configuration
# =========================

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

SYNC_TOKEN = os.getenv("SYNC_TOKEN", "dev-token-change-me")

# In-memory cache for synced photo spots
# Keyed by (lat, lon, date)
SPOT_CACHE: Dict[Tuple[float, float, str], List[dict]] = {}

# =========================
# Health
# =========================

@app.get("/health")
def health():
    return {
        "status": "ok",
        "time": datetime.utcnow().isoformat()
    }

# =========================
# File Upload (persistent)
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
# Pi → Hosted Backend Sync
# =========================

@app.post("/sync/spots")
def sync_spots(
    payload: dict,
    x_sync_token: Optional[str] = Header(None)
):
    if x_sync_token != SYNC_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid sync token")

    try:
        lat = float(payload["lat"])
        lon = float(payload["lon"])
        date = payload["date"]
        spots = payload["spots"]
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid payload format")

    key = (lat, lon, date)
    SPOT_CACHE[key] = spots

    return {
        "ok": True,
        "stored_spots": len(spots),
        "key": {
            "lat": lat,
            "lon": lon,
            "date": date
        }
    }

# =========================
# Public Photo Advice API
# (Used by iPhone app)
# =========================

@app.post("/photo-advice")
def photo_advice(payload: dict):
    try:
        lat = float(payload["lat"])
        lon = float(payload["lon"])
        date = payload["date"]
    except Exception:
        raise HTTPException(status_code=400, detail="lat, lon, and date required")

    key = (lat, lon, date)
    spots = SPOT_CACHE.get(key, [])

    return JSONResponse(
        {
            "input": {
                "lat": lat,
                "lon": lon,
                "date": date
            },
            "spots_available": len(spots),
            "ranked_spots": spots,
            "note": (
                "Spots are precomputed by Pi"
                if spots
                else "No precomputed spots yet. Pi has not synced."
            ),
            "server_time": datetime.utcnow().isoformat()
        }
    )
