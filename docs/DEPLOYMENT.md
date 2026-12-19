# Deployment: Hugging Face Spaces (Docker, free CPU)
**Why HF Spaces:** free CPU has 16 GB RAM (Render's free 512 MB is too small for PyTorch), gives HTTPS (needed for phone camera/GPS) and a public URL.
Limits: no GPU on free tier; app sleeps when idle; the disk is **not persistent** – reports are lost on restart (fine for a demo; keep your video/screenshots as evidence).

1. Create account at huggingface.co -> New Space -> SDK **Docker** -> Blank -> Public. Name e.g. `pothole-crack`.
2. On your PC:
```bat
git lfs install
git clone https://huggingface.co/spaces/<user>/pothole-crack hf-space
```
3. Copy into `hf-space`: `backend/`, `frontend/`, `models/best.pt`, `Dockerfile`, `requirements.txt`. Run `git lfs track "*.pt"` first.
4. Replace the Space's `README.md` content with this header (then anything below):
```
---
title: Pothole Crack Detection
sdk: docker
app_port: 7860
---
```
5. `git add . && git commit -m "Deploy app" && git push` (login with an HF *write* token as password). Wait for "Running".
6. Verify: open `https://<user>-pothole-crack.hf.space/health` -> must show `"model_file_present": true`. Then open `/upload.html`, test an image, `/camera.html` on your phone, and the dashboard on a laptop.
7. Write the real URL in README only after step 6 works.
Environment variables (Space -> Settings -> Variables): `IMGSZ`, `CORS_ORIGINS`, thresholds (optional).
