# Viva Questions & Answers (learn these in your own words)
1. **Detection vs segmentation?** Detection gives a box; segmentation gives the exact pixel shape (mask) of each object. Needed here so severity can use the real area.
2. **What is YOLOv8-seg?** One-stage network: backbone extracts features, neck mixes scales, head predicts boxes, classes and mask coefficients in one pass – fast enough for live use.
3. **What are pretrained weights?** Weights already learned on COCO (330k images); they know edges, textures, shapes.
4. **Fine-tuning?** Continue training those weights on our data so they learn pothole/crack; faster and needs less data than training from zero.
5. **Why not train from zero?** Little data, long time, worse accuracy; also the assignment forbids it.
6. **IoU?** Overlap area / union area of prediction and truth (0-1). For masks it uses mask pixels.
7. **mAP@50?** Average precision (area under precision-recall curve), averaged over classes, counting a prediction correct if IoU >= 0.5.
8. **mAP@50-95?** Same but averaged over IoU thresholds 0.5…0.95; rewards precise mask edges, so it is lower.
9. **Precision?** TP/(TP+FP) – how many alerts were real.
10. **Recall?** TP/(TP+FN) – how many real objects were found.
11. **Why not just accuracy?** Road is mostly background; predicting "nothing" gives high accuracy but is useless. Per-class mAP/P/R are required.
12. **Why are crack scores usually lower?** Cracks are 1-few pixels wide; a 2-pixel shift destroys IoU; annotations differ between datasets.
13. **Confidence threshold?** Minimum score to keep a detection; higher = fewer false alerts but more misses.
14. **Confusion matrix?** Table of predicted vs real class (plus background) on the validation set.
15. **Why 70/20/10?** Train learns, validation tunes/selects best epoch, test gives an honest final score.
16. **Data leakage?** Test information influencing training (e.g. same photo in train and test) → fake-high scores. We split first and keep copies of one photo together.
17. **Why split before augmenting?** Augmented copies of a test image in training would leak it.
18. **Augmentations used and why?** Flip (road orientation), mosaic (more context/small objects), brightness/HSV (sun/shade), scale (distance), motion blur (walking), contrast.
19. **Why mix datasets?** Potholes and cracks come from different sets; mixing gives both classes and more variety. Cost: different annotation styles.
20. **Why drop the `road` class?** Not required; it would create a third class and confuse metrics.
21. **How were crack masks converted?** Black/white mask → contours (OpenCV) → polygon points divided by width/height.
22. **Why 50+ epochs and why did you stop?** One epoch = one pass over training data; too few underfit. I stopped at N because (your reason: schedule finished / curves flattened – read results.png).
23. **Overfitting?** Training loss falls but validation metrics stop improving/worsen. best.pt is the best validation epoch.
24. **What does results.png show?** Loss curves and mAP/precision/recall per epoch.
25. **Severity logic?** Mask area as % of image, with thresholds per class; only a visual proxy (no depth, camera distance matters).
26. **How do you avoid duplicate reports?** Same class + GPS distance + time window (+ same-spot rule + image hash); client also needs 2 consecutive frames and has a cooldown.
27. **Weakness of that?** GPS error 5-15 m can merge nearby potholes or split one into two.
28. **GPS in the browser?** Geolocation API `watchPosition` gives latitude, longitude and accuracy; needs permission and HTTPS.
29. **Why HTTPS?** Browsers block camera and GPS on insecure pages (except localhost).
30. **What is an API / REST?** A set of URLs a program calls; `/predict` takes an image and returns JSON.
31. **Why FastAPI?** Fast, automatic validation and `/docs` page, async support.
32. **What is a WebSocket?** A kept-open two-way connection; server pushes new reports instantly instead of the page polling.
33. **Why SQLite?** Single file, no server to install, enough for this project; not for heavy multi-user production.
34. **How is the 3-second dashboard update achieved?** Report saved → server broadcasts over WebSocket immediately; latency is mainly upload + inference.
35. **How is FPS measured?** Rolling average of completed predict round trips on the camera page; depends on phone, network and server CPU.
36. **Why does free hosting give low FPS?** CPU only; no GPU on free tiers. Mitigation: smaller image size, n-seg model, ONNX export.
37. **How are false positives handled?** Confidence threshold, 2-frame rule, duplicate filter; remaining errors are counted in the road test.
38. **What would you improve?** More crack data (CrackSeg9k), harder negatives (shadows, road paint), ONNX/TFLite on phone, offline queue, face/plate blur.
39. **Safety rules?** Footpath, watch traffic, never use phone while driving, only own dashboard.
40. **Whole pipeline in one minute?** Camera frame → server model → masks → severity → GPS + dedup → SQLite → WebSocket → map pin.
