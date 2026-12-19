"""Pydantic models = the exact JSON shapes the API returns (also shown in /docs)."""
from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class Detection(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    class_name: str = Field(alias="class")          # JSON key is "class"
    confidence: float
    severity: str
    area_percent: float
    bbox: List[float]                               # [x1,y1,x2,y2] normalised 0-1
    polygon: List[List[float]]                      # segmentation mask outline, normalised 0-1


class PredictResponse(BaseModel):
    detection_count: int
    counts: Dict[str, int]
    detections: List[Detection]
    image_width: int
    image_height: int
    inference_ms: float
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    annotated_image: Optional[str] = None           # base64 JPEG data URL (only if annotated=true)


class ReportOut(BaseModel):
    id: int
    class_name: str
    severity: str
    confidence: float
    latitude: Optional[float]
    longitude: Optional[float]
    created_at: str
    image_url: str
    area_percent: float
    mask: List[List[float]]
    bbox: List[float]


class DuplicateInfo(BaseModel):
    class_name: str
    duplicate_of: int
    reason: str


class ReportResponse(BaseModel):
    status: str                                     # created | duplicate | no_detection
    reports: List[ReportOut] = []
    duplicates: List[DuplicateInfo] = []
