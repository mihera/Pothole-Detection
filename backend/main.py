"""FastAPI app: /predict, /report, /reports, /reports/{id}, /ws, plus the web pages.
Run from the project root:  uvicorn backend.main:app --host 0.0.0.0 --port 8000
"""
import os
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import List, Optional

import cv2
import numpy as np
from fastapi import (FastAPI, File, Form, HTTPException, Query, UploadFile,
                     WebSocket, WebSocketDisconnect)
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from . import database as db
from . import model as mdl
from .detection import draw_overlay, parse_result, to_data_url
from .duplicate_filter import dhash_hex, find_duplicate, max_window_s
from .schemas import PredictResponse, ReportOut, ReportResponse

ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT / "frontend"
MAX_BYTES = 10 * 1024 * 1024
MAX_SIDE = 1280


@asynccontextmanager
async def lifespan(app):
    db.init_db()
    yield


app = FastAPI(title="Pothole & Crack Detection API", version="1.0.0", lifespan=lifespan)
origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",")]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["*"], allow_headers=["*"])


class Manager:
    """Keeps the list of open dashboards and pushes new reports to all of them."""
    def __init__(self):
        self.clients: List[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.clients.append(ws)

    def disconnect(self, ws: WebSocket):
        if ws in self.clients:
            self.clients.remove(ws)

    async def broadcast(self, message: dict):
        for ws in list(self.clients):
            try:
                await ws.send_json(message)
            except Exception:
                self.disconnect(ws)


manager = Manager()


# ---------- helpers ----------
def decode_image(data: bytes):
    if not data:
        raise HTTPException(400, "Empty file.")
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Image too large (max 10 MB).")
    img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise HTTPException(400, "File is not a valid image (use JPG or PNG).")
    h, w = img.shape[:2]
    s = MAX_SIDE / max(h, w)
    if s < 1:
        img = cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
    return img


def check_gps(lat, lon):
    if (lat is None) != (lon is None):
        raise HTTPException(400, "Send both latitude and longitude, or neither.")
    if lat is not None and not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise HTTPException(400, "Latitude must be -90..90 and longitude -180..180.")


def run_model(img, conf: Optional[float]):
    try:
        model = mdl.get_model()
    except mdl.ModelNotAvailable as e:
        raise HTTPException(503, str(e))
    t0 = time.perf_counter()
    with mdl.infer_lock:
        result = model.predict(img, imgsz=mdl.IMGSZ, conf=conf if conf is not None else mdl.CONF,
                               verbose=False)[0]
    dets = parse_result(result)
    return dets, (time.perf_counter() - t0) * 1000


def process_report(img, lat, lon, conf):
    """Detect -> one candidate per class -> duplicate check -> save. Returns (response, new_reports)."""
    dets, _ = run_model(img, conf)
    if not dets:
        return {"status": "no_detection", "reports": [], "duplicates": []}, []
    now = time.time()
    img_hash = dhash_hex(img)
    annotated_name, new_reports, dups = None, [], []
    for cls in ("pothole", "crack"):
        group = [d for d in dets if d["class_name"] == cls]
        if not group:
            continue
        best = max(group, key=lambda d: d["area_percent"])      # biggest mask of this class
        recent = db.recent_for_duplicates(cls, now - max_window_s())
        dup = find_duplicate(cls, lat, lon, now, img_hash, recent)
        if dup:
            dups.append({"class_name": cls, "duplicate_of": dup["id"], "reason": dup["reason"]})
            continue
        if annotated_name is None:
            annotated_name = f"{uuid.uuid4().hex}.jpg"
            cv2.imwrite(str(db.UPLOAD_DIR / annotated_name), draw_overlay(img, dets),
                        [cv2.IMWRITE_JPEG_QUALITY, 88])
        new_reports.append(db.insert_report(cls, best["severity"], best["confidence"], lat, lon,
                                            annotated_name, best["area_percent"], best["polygon"],
                                            best["bbox"], img_hash))
    status = "created" if new_reports else "duplicate"
    return {"status": status, "reports": new_reports, "duplicates": dups}, new_reports


# ---------- endpoints ----------
@app.get("/health")
def health():
    return {"status": "ok", "model_file_present": mdl.MODEL_PATH.exists(),
            "model_loaded": mdl.model_loaded(), "imgsz": mdl.IMGSZ}


@app.post("/predict", response_model=PredictResponse)
async def predict(file: UploadFile = File(...),
                  latitude: Optional[float] = Form(None), longitude: Optional[float] = Form(None),
                  conf: Optional[float] = Form(None), annotated: bool = Form(False)):
    check_gps(latitude, longitude)
    if conf is not None and not 0 < conf < 1:
        raise HTTPException(400, "conf must be between 0 and 1.")
    img = decode_image(await file.read())
    dets, ms = await run_in_threadpool(run_model, img, conf)
    counts = {"pothole": 0, "crack": 0}
    for d in dets:
        counts[d["class_name"]] += 1
    return {
        "detection_count": len(dets), "counts": counts,
        "detections": [{**d, "class": d["class_name"]} for d in dets],
        "image_width": img.shape[1], "image_height": img.shape[0],
        "inference_ms": round(ms, 1), "latitude": latitude, "longitude": longitude,
        "annotated_image": to_data_url(draw_overlay(img, dets)) if annotated else None,
    }


@app.post("/report", response_model=ReportResponse)
async def report(file: UploadFile = File(...),
                 latitude: Optional[float] = Form(None), longitude: Optional[float] = Form(None),
                 conf: Optional[float] = Form(None)):
    check_gps(latitude, longitude)
    img = decode_image(await file.read())
    response, new_reports = await run_in_threadpool(process_report, img, latitude, longitude, conf)
    for r in new_reports:
        await manager.broadcast({"type": "new_report", "report": r})
    return response


@app.get("/reports", response_model=List[ReportOut])
def reports(limit: int = Query(500, ge=1, le=2000), offset: int = Query(0, ge=0),
            class_name: Optional[str] = Query(None, pattern="^(pothole|crack)$"),
            severity: Optional[str] = Query(None, pattern="^(minor|moderate|severe)$")):
    return db.list_reports(limit, offset, class_name, severity)


@app.get("/reports/{report_id}", response_model=ReportOut)
def one_report(report_id: int):
    r = db.get_report(report_id)
    if r is None:
        raise HTTPException(404, "Report not found.")
    return r


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    await manager.connect(ws)
    try:
        while True:
            await ws.receive_text()          # we ignore what clients send; this just keeps it open
    except WebSocketDisconnect:
        manager.disconnect(ws)
    except Exception:
        manager.disconnect(ws)


db.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(db.UPLOAD_DIR)), name="uploads")
app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")   # keep LAST
