"""SQLite storage for reports (python built-in sqlite3, no extra install)."""
import json
import os
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

DATA_DIR = Path(os.getenv("DATA_DIR", Path(__file__).resolve().parent))
UPLOAD_DIR = DATA_DIR / "uploads"
DB_PATH = DATA_DIR / "reports.db"
_lock = threading.Lock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    class_name TEXT NOT NULL,
    severity TEXT NOT NULL,
    confidence REAL NOT NULL,
    latitude REAL,
    longitude REAL,
    created_at TEXT NOT NULL,
    created_ts REAL NOT NULL,
    image_path TEXT NOT NULL,
    area_percent REAL NOT NULL,
    mask_json TEXT NOT NULL,
    bbox_json TEXT NOT NULL,
    image_hash TEXT
);
CREATE INDEX IF NOT EXISTS idx_reports_ts ON reports(created_ts);
"""


def _conn():
    c = sqlite3.connect(DB_PATH, check_same_thread=False)
    c.row_factory = sqlite3.Row
    return c


def init_db():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    with _lock, _conn() as c:
        c.executescript(SCHEMA)


def row_to_report(row) -> dict:
    return {
        "id": row["id"],
        "class_name": row["class_name"],
        "severity": row["severity"],
        "confidence": row["confidence"],
        "latitude": row["latitude"],
        "longitude": row["longitude"],
        "created_at": row["created_at"],
        "image_url": "/uploads/" + row["image_path"],
        "area_percent": row["area_percent"],
        "mask": json.loads(row["mask_json"]),
        "bbox": json.loads(row["bbox_json"]),
    }


def insert_report(class_name, severity, confidence, lat, lon, image_path,
                  area_percent, polygon, bbox, image_hash) -> dict:
    now = datetime.now(timezone.utc)
    with _lock, _conn() as c:
        cur = c.execute(
            "INSERT INTO reports (class_name,severity,confidence,latitude,longitude,created_at,"
            "created_ts,image_path,area_percent,mask_json,bbox_json,image_hash) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (class_name, severity, float(confidence), lat, lon, now.isoformat(), now.timestamp(),
             image_path, float(area_percent), json.dumps(polygon), json.dumps(bbox), image_hash))
        rid = cur.lastrowid
        row = c.execute("SELECT * FROM reports WHERE id=?", (rid,)).fetchone()
    return row_to_report(row)


def get_report(report_id: int) -> Optional[dict]:
    with _lock, _conn() as c:
        row = c.execute("SELECT * FROM reports WHERE id=?", (report_id,)).fetchone()
    return row_to_report(row) if row else None


def list_reports(limit=500, offset=0, class_name=None, severity=None) -> list:
    q, args = "SELECT * FROM reports WHERE 1=1", []
    if class_name:
        q += " AND class_name=?"; args.append(class_name)
    if severity:
        q += " AND severity=?"; args.append(severity)
    q += " ORDER BY id DESC LIMIT ? OFFSET ?"; args += [limit, offset]
    with _lock, _conn() as c:
        rows = c.execute(q, args).fetchall()
    return [row_to_report(r) for r in rows]


def recent_for_duplicates(class_name: str, since_ts: float) -> list:
    with _lock, _conn() as c:
        rows = c.execute(
            "SELECT id,class_name,latitude,longitude,created_ts,image_hash FROM reports "
            "WHERE class_name=? AND created_ts>=? ORDER BY id DESC", (class_name, since_ts)).fetchall()
    return [dict(r) for r in rows]
