"""Turns a raw YOLO result into clean detections and draws the mask overlay."""
import base64

import cv2
import numpy as np

from .severity import classify_severity, polygon_area_percent

# BGR colours per class
COLORS = {"pothole": (40, 60, 255), "crack": (0, 200, 255)}


def _np(x):
    return x.cpu().numpy() if hasattr(x, "cpu") else np.asarray(x)


def _simplify(poly: np.ndarray, max_points: int = 80) -> list:
    """Reduce polygon size (smaller JSON, faster drawing) while keeping its shape."""
    pts = poly.astype(np.float32)
    if len(pts) > max_points:
        scaled = (pts * 10000).astype(np.int32).reshape(-1, 1, 2)
        eps = 5
        approx = scaled
        while len(approx) > max_points and eps < 200:
            approx = cv2.approxPolyDP(scaled, eps, True)
            eps *= 1.6
        if len(approx) >= 3:
            pts = approx.reshape(-1, 2) / 10000.0
    return [[round(float(x), 4), round(float(y), 4)] for x, y in pts]


def parse_result(result) -> list:
    """List of dicts: class_name, confidence, severity, area_percent, bbox, polygon."""
    out = []
    if result.boxes is None or len(result.boxes) == 0 or result.masks is None:
        return out
    cls = _np(result.boxes.cls).astype(int)
    conf = _np(result.boxes.conf)
    boxes = _np(result.boxes.xyxyn)
    polys = result.masks.xyn
    for i in range(len(cls)):
        poly = _np(polys[i])
        if len(poly) < 3:
            continue
        polygon = _simplify(poly)
        area = polygon_area_percent(polygon)
        name = result.names[int(cls[i])]
        out.append({
            "class_name": name,
            "confidence": round(float(conf[i]), 4),
            "severity": classify_severity(name, area),
            "area_percent": round(area, 3),
            "bbox": [round(float(v), 4) for v in boxes[i]],
            "polygon": polygon,
        })
    return out


def draw_overlay(img_bgr, detections: list):
    """Semi-transparent filled masks + outline + label. Returns a new image."""
    h, w = img_bgr.shape[:2]
    layer = img_bgr.copy()
    polys_px = []
    for d in detections:
        pts = (np.array(d["polygon"]) * [w, h]).astype(np.int32)
        polys_px.append(pts)
        cv2.fillPoly(layer, [pts], COLORS.get(d["class_name"], (0, 255, 0)))
    out = cv2.addWeighted(layer, 0.45, img_bgr, 0.55, 0)
    thick = max(1, round(min(h, w) / 400))
    for d, pts in zip(detections, polys_px):
        color = COLORS.get(d["class_name"], (0, 255, 0))
        cv2.polylines(out, [pts], True, color, thick)
        label = f'{d["class_name"]} {d["confidence"]:.2f} {d["severity"]}'
        x, y = int(pts[:, 0].min()), int(pts[:, 1].min())
        scale = max(0.4, min(h, w) / 900)
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, scale, thick)
        y0 = max(th + 4, y)
        cv2.rectangle(out, (x, y0 - th - 4), (x + tw + 4, y0 + 2), color, -1)
        cv2.putText(out, label, (x + 2, y0 - 2), cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), thick, cv2.LINE_AA)
    return out


def to_data_url(img_bgr, quality=85) -> str:
    ok, buf = cv2.imencode(".jpg", img_bgr, [cv2.IMWRITE_JPEG_QUALITY, quality])
    return "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode()
