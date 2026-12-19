"""Loads the trained YOLOv8-seg weights once (lazy). Never fakes a model."""
import os
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = Path(os.getenv("MODEL_PATH", ROOT / "models" / "best.pt"))
IMGSZ = int(os.getenv("IMGSZ", "480"))
CONF = float(os.getenv("CONF_THRESHOLD", "0.35"))
infer_lock = threading.Lock()          # ultralytics models are not thread-safe
_model = None


class ModelNotAvailable(RuntimeError):
    pass


def get_model():
    global _model
    if _model is not None:
        return _model
    if not MODEL_PATH.exists():
        raise ModelNotAvailable(
            f"Model weights not found at {MODEL_PATH}. Train the model with the Colab notebook "
            f"and put best.pt in the models/ folder.")
    from ultralytics import YOLO        # imported late so the rest of the code works without it
    m = YOLO(str(MODEL_PATH))
    names = {int(k): v for k, v in m.names.items()}
    if names != {0: "pothole", 1: "crack"}:
        raise ModelNotAvailable(f"Unexpected class names {names}; expected {{0:'pothole',1:'crack'}}.")
    _model = m
    return _model


def model_loaded() -> bool:
    return _model is not None
