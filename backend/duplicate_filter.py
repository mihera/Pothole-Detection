"""Duplicate-report prevention.

One physical pothole is visible in many frames, so we must not create many reports.
A new detection is a DUPLICATE of an existing report when the existing report has the
SAME CLASS and any one of these rules is true (all numbers are configurable by
environment variables):

 Rule 1 (GPS + time)   : distance <= DUP_RADIUS_M (15 m) and age <= DUP_WINDOW_S (120 s)
 Rule 2 (same spot)    : distance <= DUP_SAME_SPOT_M (5 m) and age <= DUP_SAME_SPOT_WINDOW_S (1 h)
 Rule 3 (image similar): the pictures look alike (dHash hamming distance <= DUP_HASH_MAX_DIST)
                         and distance <= DUP_HASH_RADIUS_M (40 m) and age <= DUP_WINDOW_S.
                         If either report has no GPS, the distance condition is skipped.

Phone GPS is only accurate to about 5-15 m, which is why the radii are not tiny.
Trade-off: two different potholes closer than ~5-15 m can be merged into one report.
"""
import math
import os
from typing import Optional

import cv2
import numpy as np


def _f(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, default))
    except ValueError:
        return float(default)


def get_config() -> dict:
    return {
        "radius_m": _f("DUP_RADIUS_M", 15),
        "window_s": _f("DUP_WINDOW_S", 120),
        "same_spot_m": _f("DUP_SAME_SPOT_M", 5),
        "same_spot_window_s": _f("DUP_SAME_SPOT_WINDOW_S", 3600),
        "hash_max_dist": _f("DUP_HASH_MAX_DIST", 10),
        "hash_radius_m": _f("DUP_HASH_RADIUS_M", 40),
    }


def max_window_s() -> float:
    c = get_config()
    return max(c["window_s"], c["same_spot_window_s"])


def haversine_m(lat1, lon1, lat2, lon2) -> float:
    """Distance in metres between two GPS points."""
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def dhash_hex(img_bgr) -> str:
    """64-bit difference hash of an image, as 16 hex characters."""
    g = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    g = cv2.resize(g, (9, 8), interpolation=cv2.INTER_AREA)
    bits = (g[:, 1:] > g[:, :-1]).flatten()
    value = 0
    for b in bits:
        value = (value << 1) | int(b)
    return f"{value:016x}"


def hamming_hex(a: str, b: str) -> int:
    return bin(int(a, 16) ^ int(b, 16)).count("1")


def find_duplicate(class_name: str, lat: Optional[float], lon: Optional[float],
                   now_ts: float, img_hash: str, recent: list) -> Optional[dict]:
    """Return {'id':..., 'reason':...} of the matching report, or None if it is new.
    `recent` = rows from the database (dicts with class_name, latitude, longitude,
    created_ts, image_hash, id)."""
    c = get_config()
    for r in recent:
        if r["class_name"] != class_name:
            continue
        age = now_ts - r["created_ts"]
        have_gps = None not in (lat, lon, r["latitude"], r["longitude"])
        dist = haversine_m(lat, lon, r["latitude"], r["longitude"]) if have_gps else None
        if have_gps:
            if dist <= c["radius_m"] and age <= c["window_s"]:
                return {"id": r["id"], "reason": f"gps+time ({dist:.1f} m, {age:.0f} s)"}
            if dist <= c["same_spot_m"] and age <= c["same_spot_window_s"]:
                return {"id": r["id"], "reason": f"same spot ({dist:.1f} m, {age:.0f} s)"}
        if r.get("image_hash") and age <= c["window_s"]:
            hd = hamming_hex(img_hash, r["image_hash"])
            if hd <= c["hash_max_dist"] and (dist is None or dist <= c["hash_radius_m"]):
                return {"id": r["id"], "reason": f"image similarity (hamming {hd})"}
    return None
