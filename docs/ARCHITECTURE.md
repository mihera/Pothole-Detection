# Architecture & Algorithms

```
Phone browser (camera.html)                         Server (FastAPI)                      Dashboard (index.html)
 getUserMedia -> small JPEG frame --POST /predict--> YOLOv8-seg -> masks (polygons)
 draws masks on canvas  <---------- JSON ----------- 
 same detection in 2+ frames
 full-res frame + GPS  --POST /report-------------> detect again -> severity -> duplicate check
                                                     -> save annotated JPG + SQLite row -----> WebSocket /ws -> new pin (no refresh)
```
**Why the server re-runs detection on /report:** the saved photo and severity are produced by trusted server code, and the annotated image is drawn once at full quality.

## Model
YOLOv8-seg predicts, for each object: a box, a class, a confidence and a **mask** (pixel-level shape). Backbone/neck/head are COCO-pretrained; we *fine-tune* on pothole+crack data so it learns the 2 new classes quickly with limited data.

## Dataset handling
Roboflow sets are already YOLO polygons (we drop the `road` class). CRACK500/DeepCrack give black/white masks → `cv2.findContours` → polygon → normalised coordinates. Invalid/tiny annotations and duplicate images are removed. Split 70/20/10 per source with groups kept together, before augmenting.

## Severity
`area% = polygon area / image area * 100` (shoelace formula). Potholes: <2 minor, 2-8 moderate, >=8 severe. Cracks (thin): <0.5, 0.5-2, >=2. Proxy only: distance to the camera changes size and depth is unknown.

## Duplicate prevention
Same class AND one of: (1) within 15 m and 120 s; (2) within 5 m and 1 h; (3) similar picture (dHash) within 40 m and 120 s. Client side adds: detection must appear in 2 consecutive frames with conf >= 0.5, and 4 s cool-down per class. GPS error (5-15 m) is why radii are not smaller; two potholes closer than that may merge.

## Database table `reports`
id, class_name, severity, confidence, latitude, longitude, created_at (UTC ISO), created_ts, image_path, area_percent, mask_json (polygon), bbox_json, image_hash.

## Performance honesty
FPS is measured live on the camera page (rolling average of the last 20 round trips). On free CPU servers expect low FPS; lower `IMGSZ`/`SEND_WIDTH`, or run the app on your laptop (same Wi-Fi + HTTPS tunnel) for the demo if the deployed one is too slow.
