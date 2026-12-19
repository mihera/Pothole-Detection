# Real-Time Pothole & Crack Detection

Phone camera → YOLOv8-seg (pothole / crack **masks**) → severity + GPS → FastAPI → SQLite → live Leaflet map (WebSocket).
Built for the BeRAM ML Assignment, Round 2.

> **Status legend** – ✅ implemented & tested here · 🟡 implemented, needs your run/verification · ⏳ pending (needs you)
> Fill the 🟡/⏳ items with YOUR real numbers. Nothing in this README is measured until you replace the "TO FILL" markers.

## Features
| Feature | Status |
|---|---|
| Severity from mask area, configurable thresholds | ✅ unit-tested |
| Duplicate prevention (GPS distance + time + class + image hash) | ✅ unit-tested |
| SQLite storage, report API logic | ✅ unit-tested (DB) |
| FastAPI `/predict`, `/report`, `/reports`, `/reports/{id}`, `/ws`, `/health` | 🟡 code complete; run on your PC |
| Live camera page (rear camera, masks, FPS meter, GPS, auto-report) | 🟡 needs phone + HTTPS |
| Dashboard (map, pins by class/severity, live WebSocket, stats, popup with photo) | 🟡 |
| Image upload page (original / annotated / masks / table) | 🟡 |
| Model training notebook | 🟡 run on Colab |
| Offline mode, face/plate blur, on-phone model (bonus) | ⏳ not implemented |

## Datasets
| Dataset | Used for | Licence |
|---|---|---|
| Potholes Detection Segmentation (Roboflow, project-uyrxf) | pothole | CC BY 4.0 (per assignment) – TO FILL after checking page |
| Potholes and Roads Instance Segmentation (Roboflow, road-dataset-rpv8i) – pothole class only, `road` dropped | pothole | TO FILL (see dataset page) |
| CRACK500 | crack | TO FILL (see repo) |
| DeepCrack | crack | TO FILL (see repo) |

**Why these:** two Roboflow sets give many pothole masks already in YOLO format; the crack sets give pixel masks of thin cracks, converted to polygons. Mixing them gives both classes. Split 70/20/10 *per source, before augmentation*, grouping copies of the same photo together (no leakage). Details: `docs/ARCHITECTURE.md`.

## Results (from the notebook – TO FILL with real numbers)
| Class | Precision | Recall | Mask mAP@50 | Mask mAP@50-95 |
|---|---|---|---|---|
| pothole | | | | |
| crack | | | | |
Training files: `models/best.pt`, `results/results.png`, `results/confusion_matrix.png`, `results/val_predictions.jpg`, `docs/training_report.md`.
Measured FPS: GPU (Colab) = TO FILL · phone→server live FPS = TO FILL (shown on the camera page).

## Run locally (Windows 11)
```bat
git clone <your-repo-url> && cd pothole-crack-detection
py -3.11 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
:: put your trained best.pt in models\best.pt
python tests\test_logic.py
uvicorn backend.main:app --host 0.0.0.0 --port 8000
```
Open http://localhost:8000 (dashboard), `/camera.html`, `/upload.html`, `/docs` (API explorer), `/health`.
**Phone camera/GPS need HTTPS.** Use the deployed link, or run `ngrok http 8000` and open the https URL on the phone.

## API
| Method | Path | Description |
|---|---|---|
| GET | `/health` | status, whether `best.pt` exists/loaded |
| POST | `/predict` | form: `file`, optional `latitude`,`longitude`,`conf`,`annotated=true`. Returns `detection_count`, `counts`, `detections[{class,confidence,severity,area_percent,bbox,polygon}]`, optional base64 annotated image |
| POST | `/report` | form: `file`, optional `latitude`,`longitude`. Detects, dedups, saves, broadcasts. `status`: created / duplicate / no_detection |
| GET | `/reports` | list (`limit`,`offset`,`class_name`,`severity`) |
| GET | `/reports/{id}` | one report |
| WS | `/ws` | pushes `{"type":"new_report","report":{...}}` |

Example: `curl -F "file=@road.jpg" -F "annotated=false" http://localhost:8000/predict`

## Configuration (environment variables)
`MODEL_PATH`, `IMGSZ` (default 480), `CONF_THRESHOLD` (0.35), `DATA_DIR`, `CORS_ORIGINS`, severity: `SEV_POTHOLE_MODERATE/SEVERE` (2/8 %), `SEV_CRACK_MODERATE/SEVERE` (0.5/2 %), duplicates: `DUP_RADIUS_M` (15), `DUP_WINDOW_S` (120), `DUP_SAME_SPOT_M` (5), `DUP_SAME_SPOT_WINDOW_S` (3600), `DUP_HASH_MAX_DIST` (10), `DUP_HASH_RADIUS_M` (40).
Severity is a *visual proxy* from mask area – it cannot measure depth or real danger.

## Real road test (TO FILL – see `docs/ROAD_TEST.md`)
| Date | Distance | Actual potholes | Actual cracks | Found | Missed | False alerts | Precision | Recall |
|---|---|---|---|---|---|---|---|---|
| | | | | | | | | |

## Deployment
Live link: TO FILL · Demo video: TO FILL. Steps: `docs/DEPLOYMENT.md`.
Free CPU hosting runs the model at a few FPS at most – we report the FPS actually measured.

## Safety
Walk on the footpath/side of the road, watch traffic, never use the phone while driving or riding. Reports go only to this project's own dashboard, never to any government site/app.

## Screenshots
TO ADD: dashboard, live camera, upload result.
