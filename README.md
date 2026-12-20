# ROADWATCH – Real-Time Pothole & Crack Detection

ROADWATCH is a road damage detection system that uses computer vision to identify potholes and cracks in road images. The project uses a YOLOv8 segmentation model to detect damaged areas, estimate their severity, and generate reports with location details.

The web application provides a dashboard where users can view detected road damage, check reports, and see their locations on a live map.

## Live Demo

- **Frontend:** [ROADWATCH Web App](https://pothole-detection-frontend-eta.vercel.app/)
- **Backend:** [FastAPI Backend](https://roadwatch-backend-faaf.onrender.com/)
- **API Documentation:** [Swagger UI](https://roadwatch-backend-faaf.onrender.com/docs)

## Features

- Detects potholes and road cracks using YOLOv8 segmentation.
- Generates segmentation masks to highlight damaged areas.
- Estimates damage severity based on the size of the detected region.
- Uses GPS coordinates to associate reports with locations.
- Checks for duplicate reports using location, time, damage class, and image similarity.
- Stores detection reports in an SQLite database.
- Displays reports and their locations on an interactive Leaflet map.
- Updates the dashboard in real time using WebSockets.
- Allows users to upload road images and view detection results.

## Technologies Used

| Area | Technologies |
|---|---|
| Machine Learning | Python, YOLOv8 Segmentation |
| Image Processing | OpenCV |
| Backend | FastAPI, Uvicorn |
| Frontend | HTML, CSS, JavaScript |
| Database | SQLite |
| Maps | Leaflet.js |
| Communication | REST API, WebSockets |
| Deployment | Vercel, Render |
| Model Training | Google Colab |

## How It Works

1. The user captures or uploads an image of a road.
2. The YOLOv8 model processes the image and detects potholes and cracks.
3. Segmentation masks highlight the damaged portions of the road.
4. The system estimates severity based on the detected mask area.
5. GPS coordinates are added to the report when available.
6. The backend checks whether a similar report already exists.
7. New reports are saved in the SQLite database.
8. The dashboard displays the reports on a map and updates when new reports are submitted.

## Model & Dataset

We trained a YOLOv8 segmentation model to detect two types of road damage:

- Potholes
- Cracks

The training data includes the following datasets:

- Potholes Detection Segmentation (Roboflow)
- Potholes and Roads Instance Segmentation (Roboflow)
- CRACK500
- DeepCrack

The model produces segmentation masks that are also used for severity estimation. Severity is based on the visible damaged area, so it should be treated as an estimate rather than an actual measurement of pothole depth or road safety.

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Check backend and model status |
| POST | `/predict` | Run pothole and crack detection |
| POST | `/report` | Submit and save a damage report |
| GET | `/reports` | Get all stored reports |
| GET | `/reports/{id}` | Get a specific report |
| WebSocket | `/ws` | Receive live report updates |

## Running Locally

### Requirements
- Python 3.11
- Git

### 1. Clone the repository

```bash
git clone https://github.com/mihera/Pothole-Detection.git
cd Pothole-Detection
```

### 2. Create a virtual environment

```bash
python -m venv venv
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Add the trained model

Place `best.pt` in the configured model directory and set `MODEL_PATH` if required.

### 5. Start the backend

```bash
uvicorn backend.main:app --reload
```

Open the application at:

`http://localhost:8000`

API documentation is available at:

`http://localhost:8000/docs`

**Note:** Access to the phone camera and GPS requires HTTPS. Use the deployed application when accessing these features from a phone.

## Project Structure

```text
Pothole-Detection/
├── backend/
├── frontend/
├── models/
├── training/
├── tests/
├── docs/
├── requirements.txt
└── README.md
```

## Future Improvements

- Improving detection accuracy in different weather and lighting conditions.
- Adding more road damage categories.
- Integrating reports with road maintenance systems.
- Improving performance on mobile devices.

## Limitations

Severity is estimated using the area of the segmentation mask. The system does not measure the actual depth of potholes. Detection results can also vary depending on image quality, lighting, and processing hardware.

---

**Developed as a Machine Learning and Full-Stack Web Development Project.**
