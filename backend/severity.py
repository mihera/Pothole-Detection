"""Severity from mask area.

IMPORTANT: this is only a *visual proxy*. A big mask in the image can be a small
pothole close to the camera, and a small mask can be a deep, dangerous pothole far
away. We cannot measure depth or real-world size from one 2-D phone image.

Thresholds are the % of the whole image covered by the mask. They can be changed
with environment variables (no code change needed). Cracks are thin, so their
thresholds are smaller than for potholes.
"""
import os


def _f(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, default))
    except ValueError:
        return float(default)


def get_thresholds() -> dict:
    return {
        "pothole": (_f("SEV_POTHOLE_MODERATE", 2.0), _f("SEV_POTHOLE_SEVERE", 8.0)),
        "crack": (_f("SEV_CRACK_MODERATE", 0.5), _f("SEV_CRACK_SEVERE", 2.0)),
    }


def polygon_area_percent(polygon) -> float:
    """Area of a polygon of normalised (0-1) points, as % of the image (shoelace formula)."""
    n = len(polygon)
    if n < 3:
        return 0.0
    s = 0.0
    for i in range(n):
        x1, y1 = polygon[i]
        x2, y2 = polygon[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return abs(s) / 2.0 * 100.0


def classify_severity(class_name: str, area_percent: float) -> str:
    moderate, severe = get_thresholds().get(class_name, get_thresholds()["pothole"])
    if area_percent >= severe:
        return "severe"
    if area_percent >= moderate:
        return "moderate"
    return "minor"
