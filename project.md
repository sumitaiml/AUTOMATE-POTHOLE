# PROJECT.md — Automated Pothole Mapper (India)

> A full-stack web application that detects potholes from dashcam/phone video
> using computer vision, geotags each detection, and displays them on an
> interactive map of India — built entirely with free tools, $0 cost.

---

## Table of Contents
1. [Overview](#1-overview)
2. [Problem Statement & Goals](#2-problem-statement--goals)
3. [System Architecture](#3-system-architecture)
4. [Tech Stack](#4-tech-stack)
5. [Features](#5-features)
6. [Data Pipeline & Model](#6-data-pipeline--model)
7. [Repository Structure](#7-repository-structure)
8. [Database Schema](#8-database-schema)
9. [API Reference](#9-api-reference)
10. [Frontend Design & India Map Setup](#10-frontend-design--india-map-setup)
11. [Local Setup](#11-local-setup)
12. [Model Training Guide](#12-model-training-guide)
13. [Deployment Guide (Free Tier)](#13-deployment-guide-free-tier)
14. [Testing Plan](#14-testing-plan)
15. [Environment Variables](#15-environment-variables)
16. [Known Limitations](#16-known-limitations)
17. [Roadmap](#17-roadmap)
18. [Cost Breakdown](#18-cost-breakdown)
19. [Using an AI Coding Tool to Build This ("Vibe Coding" Brief)](#19-using-an-ai-coding-tool-to-build-this-vibe-coding-brief)
20. [License & Credits](#20-license--credits)

---

## 1. Overview

**Automated Pothole Mapper** detects potholes from ordinary driving video,
geotags each detection with GPS coordinates, and plots them on an interactive,
India-focused map — with zero recurring cost.

| | |
|---|---|
| **Project type** | Full-stack web application (ML inference + REST API + interactive map) |
| **Primary users** | Municipal road inspection teams, civic-tech volunteers, individual drivers reporting road conditions |
| **Core capability** | Video/image → pothole detection → GPS-tagged map centered on India |
| **Cost to run** | $0 (free tiers only — see [Section 18](#18-cost-breakdown)) |

---

## 2. Problem Statement & Goals

**Problem:** Potholes are typically reported manually (phone calls, complaint
forms), which is slow, inconsistent, and easy to miss. Municipalities lack a
low-cost, scalable way to continuously survey road conditions.

**Goals:**
- Automatically detect potholes from ordinary dashcam or phone video — no special hardware.
- Convert detections into precise, deduplicated map locations.
- Present results on a simple, shareable web map focused on India.
- Keep the entire stack free to build, run, and host at small/demo scale.

**Non-goals (v1):**
- Not a real-time traffic-safety alert system.
- Not a replacement for official municipal inspection — output is a triage/reporting aid.
- Not optimized for extreme weather/nighttime conditions in the first version.

---

## 3. System Architecture

```
┌────────────────────┐          HTTPS / REST          ┌──────────────────────────┐
│      FRONTEND        │ ─────────────────────────────▶ │        BACKEND            │
│  (HTML/JS + Leaflet   │                                │      (FastAPI, Python)    │
│   map, India-centered)│ ◀───────────────────────────── │                            │
│                        │        JSON / GeoJSON         │  - Upload handling         │
│  - Upload video + GPX  │                                │  - YOLOv8 inference        │
│  - Interactive map     │                                │  - GPS timestamp matching  │
│  - Detection list/     │                                │  - Deduplication (DBSCAN)  │
│    filters              │                                │  - CRUD endpoints          │
└────────────────────┘                                └───────────┬──────────────┘
                                                                     │
                                                                     ▼
                                                       ┌──────────────────────┐
                                                       │      DATABASE           │
                                                       │ SQLite (dev) /           │
                                                       │ Supabase Postgres (prod) │
                                                       └──────────────────────┘

                        Offline, one-time process (not part of live app):
                        ┌───────────────────────────────────┐
                        │  Google Colab (free GPU)             │
                        │  - Dataset annotation (Roboflow)     │
                        │  - YOLOv8 training → best.pt          │
                        └───────────────────────────────────┘
```

**Data flow (upload mode):**
1. User uploads a driving video + a GPX GPS track through the frontend.
2. Backend saves the files, runs YOLOv8 inference on sampled frames.
3. For each detection, the backend matches the frame's timestamp to the nearest GPS point in the track.
4. Nearby duplicate detections (same physical pothole, multiple frames) are clustered and merged via DBSCAN.
5. Unique pothole records are written to the database.
6. Frontend fetches all records and renders them as markers on a Leaflet/OpenStreetMap map centered on and bounded to India.

---

## 4. Tech Stack

| Layer | Technology | Why | Cost |
|---|---|---|---|
| Detection model | YOLOv8 (Ultralytics, nano/small) | Fast, accurate, free, easy to fine-tune | Free |
| Model training | Google Colab (free T4 GPU) | No local GPU needed | Free |
| Annotation | Roboflow (free tier) or LabelImg | Free bounding-box labeling + augmentation | Free |
| Backend | FastAPI (Python) | Async, fast, simple REST + file upload support | Free |
| Video/image processing | OpenCV | Frame extraction, sampling | Free |
| GPS parsing | gpxpy | Reads standard GPX track files | Free |
| Clustering | scikit-learn (DBSCAN) | Deduplicates repeated detections by proximity | Free |
| Database (dev) | SQLite | Zero-config local development | Free |
| Database (prod) | Supabase (free Postgres tier) | Free hosted Postgres, persists across redeploys | Free |
| Frontend | HTML/CSS/JS + Leaflet.js (or React) | Leaflet needs no API key; renders OpenStreetMap tiles | Free |
| Map data/tiles | **OpenStreetMap** (or Bhuvan for India-specific detail) | Free, no API key, full India road-level coverage | Free |
| Backend hosting | Render.com free tier or Hugging Face Spaces | Free Python app hosting | Free |
| Frontend hosting | Vercel / Netlify / GitHub Pages | Free static hosting | Free |
| Version control | GitHub | Free, integrates with all hosting above | Free |

**Note on the map source:** India is not a special/paid region — OpenStreetMap
already has full detailed road-level coverage of India at no cost, same as
anywhere else in the world. No billing account, no API key. An alternative
free option is **Bhuvan**, ISRO's official Indian map/geospatial service, if
government-sourced map data is preferred over OpenStreetMap.

---

## 5. Features

### v1 (MVP)
- [ ] Upload a video + GPX track via web UI
- [ ] Backend runs pothole detection on sampled frames
- [ ] GPS-tag each detection by matching timestamps
- [ ] Deduplicate detections of the same physical pothole
- [ ] Store results in a database
- [ ] Display all detections as markers on an interactive map centered on India
- [ ] Click a marker to see confidence score and detection time

### v1.5 (near-term)
- [ ] List/table view of detections (sortable, filterable by date/confidence)
- [ ] Export detections as CSV / GeoJSON
- [ ] Severity estimate based on bounding-box size
- [ ] Basic auth (single shared login) to prevent public spam uploads

### v2 (stretch)
- [ ] Live capture mode: browser camera + GPS, streamed frame-by-frame
- [ ] Multi-user accounts and submission history
- [ ] Admin dashboard to verify/reject auto-detected potholes
- [ ] Heatmap view (density of potholes by area/state)
- [ ] Scheduled report generation (e.g., weekly PDF for a municipal team)

---

## 6. Data Pipeline & Model

**Dataset options:**
- Public: Kaggle pothole detection datasets (YOLO-format annotations, several thousand images).
- Custom: dashcam footage annotated in Roboflow (free tier, ≤10k images/exports).

**Model:** YOLOv8n (nano) or YOLOv8s (small) — chosen for a good speed/accuracy tradeoff on CPU-only free hosting tiers.

**Training config (starting point):**
```yaml
model: yolov8n.pt
epochs: 100
imgsz: 640
batch: 16
```

**Inference sampling:** every 10th frame is processed by default (configurable) to balance detection coverage against compute cost, since consecutive frames are highly redundant.

**Deduplication:** DBSCAN clustering on (lat, lon) pairs with `eps≈0.00007` (~7–8 meters) and `min_samples=2`, so a pothole seen across multiple frames is stored once.

**Confidence threshold:** default `0.5`; tunable per deployment based on false-positive tolerance.

---

## 7. Repository Structure

```
pothole-mapper/
├── backend/
│   ├── main.py                 # FastAPI app, endpoints
│   ├── models.py                # SQLAlchemy ORM models
│   ├── database.py              # DB engine/session setup
│   ├── inference.py             # YOLO loading + detection helpers
│   ├── gps_utils.py             # GPX parsing + timestamp matching
│   ├── clustering.py            # DBSCAN dedup logic
│   ├── best.pt                  # Trained YOLOv8 weights (added manually)
│   ├── requirements.txt
│   ├── uploads/                 # Temp storage for uploaded videos/GPX (gitignored)
│   └── potholes.db              # SQLite (dev only, gitignored)
├── frontend/
│   ├── index.html               # Map + upload UI
│   ├── style.css
│   ├── app.js
│   └── assets/
├── training/
│   ├── train_model.ipynb        # Colab training notebook
│   └── data.yaml                # Dataset config for YOLO
├── docs/
│   └── PROJECT.md               # This file
├── .env.example
├── .gitignore
└── README.md
```

---

## 8. Database Schema

### Table: `potholes`

| Column | Type | Description |
|---|---|---|
| `id` | Integer, PK | Auto-increment ID |
| `lat` | Float | Latitude of detection |
| `lon` | Float | Longitude of detection |
| `confidence` | Float | Model confidence score (0–1) |
| `detected_at` | DateTime | Timestamp of detection (video-relative, mapped to real time) |
| `image_path` | String, nullable | Optional path to a saved detection crop/thumbnail |
| `source_video` | String, nullable | Filename of the source video, for traceability |
| `status` | String, default `"unverified"` | For future admin verification workflow (`unverified` / `confirmed` / `rejected`) |

### (v2) Table: `users`
| Column | Type | Description |
|---|---|---|
| `id` | Integer, PK | Auto-increment ID |
| `email` | String, unique | Login identity |
| `role` | String | `admin` / `contributor` |

---

## 9. API Reference

Base URL (local dev): `http://localhost:8000`

### `POST /process-video`
Uploads a video and matching GPX track, runs the full detection pipeline, and stores results.

**Request:** `multipart/form-data`
| Field | Type | Required |
|---|---|---|
| `video` | file (.mp4) | Yes |
| `gpx` | file (.gpx) | Yes |

**Response `200`:**
```json
{ "status": "done", "detections_found": 14 }
```

### `GET /potholes`
Returns all stored, deduplicated pothole detections.

**Response `200`:**
```json
[
  {
    "id": 1,
    "lat": 27.4924,
    "lon": 77.6737,
    "confidence": 0.82,
    "detected_at": "2026-08-21T09:14:02"
  }
]
```

### `GET /potholes/export?format=csv|geojson` *(v1.5)*
Returns all detections in the requested export format.

### `DELETE /potholes/{id}` *(v1.5, admin only)*
Removes a false-positive detection.

### `POST /detect-frame` *(v2, live capture mode)*
Accepts a single image + coordinate pair; returns whether a pothole was detected in that frame.

---

## 10. Frontend Design & India Map Setup

**v1 (simplest):** static HTML/CSS/JS page using Leaflet.js.
- Top bar: file upload inputs (video, GPX) + "Process & Map" button + status text.
- Main area: full-height Leaflet map, OpenStreetMap tile layer, **centered on and bounded to India**.
- Markers: red circle markers, sized/colored optionally by confidence; popup shows confidence + timestamp.

### How marking on the map actually works
Every detection is stored as just a **latitude/longitude pair** (from the GPS
timestamp matching + DBSCAN clustering steps). The map itself doesn't need any
special "India version" — OpenStreetMap already has full detailed coverage of
India (roads, cities, villages) for free. "Using an India map" is really just:
1. Setting the map's **default center + zoom** to India
2. Restricting the **pannable bounds** so users can't scroll away to other countries
3. Plotting markers using the lat/lon values already being detected

### Reference implementation

```javascript
// Center on India and lock panning to India's bounding box
const map = L.map('map', {
  center: [22.9734, 78.6569],   // approximate geographic center of India
  zoom: 5,                       // shows the whole country
  minZoom: 5,
  maxBounds: [                   // keeps panning locked to India
    [6.0, 68.0],   // southwest corner
    [37.5, 97.5]   // northeast corner
  ],
  maxBoundsViscosity: 1.0
});

L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
  attribution: '© OpenStreetMap contributors'
}).addTo(map);

async function loadPotholes() {
  const res = await fetch(`${API_URL}/potholes`);
  const data = await res.json();

  const markers = [];
  data.forEach(p => {
    const marker = L.circleMarker([p.lat, p.lon], {
      radius: 7,
      color: "red",
      fillColor: "#e74c3c",
      fillOpacity: 0.8,
      weight: 2
    }).bindPopup(`
      <b>Pothole detected</b><br>
      Confidence: ${(p.confidence * 100).toFixed(0)}%<br>
      Detected: ${p.detected_at}
    `);
    marker.addTo(map);
    markers.push(marker);
  });

  // Auto-zoom to fit all detected potholes for this session
  if (markers.length > 0) {
    const group = L.featureGroup(markers);
    map.fitBounds(group.getBounds().pad(0.2));
  }
}

loadPotholes();
```

### Map source options (both free)
| Option | Notes |
|---|---|
| **OpenStreetMap** (used above) | Standard choice, works everywhere, no signup, no API key |
| **Bhuvan** (ISRO's official India map service) | India-specific, government-sourced geospatial data, also free |

**v1.5+:** optionally migrate to React for a proper component structure
(`<MapView>`, `<UploadPanel>`, `<DetectionTable>`, `<ExportButton>`), still
using Leaflet (via `react-leaflet`) for the map.

**Design principles:**
- No API keys required anywhere in the frontend.
- Mobile-first layout, since users may upload from a phone after a drive.
- Clear processing/loading state — video inference can take seconds to a few minutes depending on length.

---

## 11. Local Setup

### Prerequisites
- Python 3.10+
- pip
- (Optional) Node.js if using a React frontend instead of static HTML

### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```
Backend runs at `http://localhost:8000`.

### Frontend
```bash
cd frontend
python -m http.server 5500
```
Open `http://localhost:5500` in a browser. Ensure `API_URL` in `app.js` points to `http://localhost:8000`.

### First run
1. Place your trained `best.pt` in `backend/`.
2. Start backend, then frontend.
3. Upload a short sample video + a matching `.gpx` track.
4. Confirm markers render correctly on the India-centered map.

---

## 12. Model Training Guide

1. Prepare a labeled dataset (Kaggle download, or your own footage annotated in Roboflow) in YOLO format with a `data.yaml` pointing to `train/`, `val/` image and label folders.
2. Open `training/train_model.ipynb` in Google Colab, set runtime to GPU (free T4).
3. Run:
   ```python
   !pip install ultralytics
   from ultralytics import YOLO
   model = YOLO("yolov8n.pt")
   model.train(data="data.yaml", epochs=100, imgsz=640, batch=16)
   ```
4. Review `runs/detect/train/results.png` for precision/recall/mAP curves.
5. Validate: `model.val()` — target mAP50 > 0.6 as a usable baseline.
6. Download `runs/detect/train/weights/best.pt` and copy it into `backend/`.
7. Re-train periodically as more field data is collected, to improve accuracy on India-specific road types/lighting conditions.

---

## 13. Deployment Guide (Free Tier)

### Backend → Render.com (or Hugging Face Spaces)
1. Push the `backend/` folder to a GitHub repo.
2. Create a new Web Service on Render, connect the repo.
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
5. Note the deployed backend URL, e.g. `https://pothole-mapper-api.onrender.com`.

### Database → Supabase (free Postgres)
1. Create a free Supabase project.
2. Copy the Postgres connection string.
3. Update `database.py`'s `SQLALCHEMY_DATABASE_URL` to the Supabase connection string (via an environment variable, not hardcoded).
4. Re-deploy backend so tables are created against Postgres instead of SQLite.

### Frontend → Vercel / Netlify / GitHub Pages
1. Push `frontend/` to GitHub.
2. Connect the repo to Vercel or Netlify (auto-detects static sites), or enable GitHub Pages on the repo.
3. Update `API_URL` in `app.js` to the deployed backend URL.
4. Deploy — you'll get a public URL like `https://pothole-mapper.vercel.app`.

### CORS
On the backend, restrict `allow_origins` in the CORS middleware to your deployed frontend domain instead of `"*"` once in production.

---

## 14. Testing Plan

| Test | Method |
|---|---|
| Model accuracy | Validate against a held-out test set; track mAP50, precision, recall |
| GPS matching accuracy | Manually verify a sample of detections against known pothole locations |
| Deduplication correctness | Confirm a single real pothole doesn't produce multiple map markers |
| API contract | Test `/process-video` and `/potholes` with sample files (e.g. via `pytest` + FastAPI `TestClient`) |
| Frontend rendering | Manual test across desktop + mobile browsers |
| India map bounds | Confirm panning is actually locked within India's bounding box |
| End-to-end | Upload a known test video + GPX, confirm expected number/location of markers |
| Load handling | Confirm reasonable behavior for a 5–10 minute video upload (processing time, timeouts) |

---

## 15. Environment Variables

`.env.example`:
```
DATABASE_URL=sqlite:///./potholes.db
# For production (Supabase):
# DATABASE_URL=postgresql://user:password@host:port/dbname

MODEL_PATH=best.pt
DETECTION_CONFIDENCE_THRESHOLD=0.5
FRAME_SAMPLE_RATE=10
ALLOWED_ORIGINS=http://localhost:5500

# India map bounds (used by frontend)
MAP_CENTER_LAT=22.9734
MAP_CENTER_LON=78.6569
MAP_DEFAULT_ZOOM=5
MAP_BOUNDS_SW_LAT=6.0
MAP_BOUNDS_SW_LON=68.0
MAP_BOUNDS_NE_LAT=37.5
MAP_BOUNDS_NE_LON=97.5
```

---

## 16. Known Limitations

- Detection accuracy depends heavily on training data quality/quantity — expect more false positives on road types not represented in training.
- GPS accuracy from consumer phones is typically 3–8 meters, which affects pothole location precision.
- Low light, rain, or motion blur reduce detection reliability; v1 is optimized for daytime, clear conditions.
- Free hosting tiers (Render/Hugging Face free CPU) may be slow for long videos or may sleep after inactivity, causing a cold-start delay.
- SQLite (dev) does not persist across some free-tier redeploys — use Supabase for anything beyond local testing.
- OpenStreetMap's standard tile server has a fair-use policy — fine for demo/small-scale use, but heavy production traffic should eventually self-host tiles or use a CDN.

---

## 17. Roadmap

| Phase | Focus |
|---|---|
| Phase 1 | MVP: upload → detect → map centered on India (this document's v1 scope) |
| Phase 2 | Export, filtering, severity scoring, basic auth |
| Phase 3 | Live capture mode from mobile browser |
| Phase 4 | Multi-user roles, admin verification workflow |
| Phase 5 | Heatmaps by state/city, scheduled reporting, municipal integration |

---

## 18. Cost Breakdown

| Component | Free tier limit | Cost |
|---|---|---|
| Google Colab GPU | Usage-capped, resets periodically | $0 |
| Roboflow | Up to 10,000 images | $0 |
| Render.com / Hugging Face Spaces | Limited CPU hours, may sleep when idle | $0 |
| Supabase Postgres | 500MB database, limits on rows/bandwidth | $0 |
| Vercel / Netlify / GitHub Pages | Generous free static hosting limits | $0 |
| OpenStreetMap tiles (India coverage included) | Fair-use policy, no key required | $0 |
| Bhuvan (alternative India map source) | Free, government-provided | $0 |
| **Total to build and run at small/demo scale** | | **$0** |

*Note: all free tiers have fair-use or usage limits — for heavy production traffic, some components would eventually need a paid tier.*

---

## 19. Using an AI Coding Tool to Build This ("Vibe Coding" Brief)

If using a tool like Claude Code, Cursor, Bolt.new, Replit AI, Lovable, or v0
to generate this project, give it a precise spec rather than a vague
description — this avoids the tool guessing at tech choices and reaching for
paid services (e.g. Google Maps API) instead of the free stack above.

### Hard requirements to give the tool
- Use **exactly** the tech stack in [Section 4](#4-tech-stack) — no substitutions.
- Follow the **repository structure** in [Section 7](#7-repository-structure).
- Implement the **database schema** in [Section 8](#8-database-schema) and **API endpoints** in [Section 9](#9-api-reference) exactly as specified.
- Frontend map must be **centered on India and bounded** per [Section 10](#10-frontend-design--india-map-setup) — do not default to a world view or use a paid map provider.
- Explicitly forbid: Google Maps API, Mapbox paid tiers, any billed cloud service, or any dependency requiring a credit card.

### Build order to request (incremental, not all at once)
1. Scaffold the repo structure and empty files.
2. Build `database.py` + `models.py`.
3. Build `gps_utils.py` (GPX parsing + nearest-timestamp matching).
4. Build `clustering.py` (DBSCAN dedup).
5. Build `inference.py` (YOLO model loading + single-frame prediction).
6. Build `main.py` wiring the endpoints together, with CORS enabled.
7. Build `frontend/index.html` + `app.js` + `style.css` per the India map spec.
8. Write `README.md` and `.env.example`.
9. Stop and review before adding anything not in this document.

### What to provide yourself (don't let the tool fabricate these)
- `backend/best.pt` — trained separately in Google Colab (see [Section 12](#12-model-training-guide)); no AI coding tool can generate a working detection model from nothing.
- A sample test video + `.gpx` file for local testing.

### How to validate the tool's output
- `uvicorn main:app --reload` starts without errors.
- `GET /potholes` returns `[]` on an empty database.
- Uploading a sample video + gpx via `POST /process-video` returns a detection count and populates the database.
- Opening `frontend/index.html` shows a map centered on India with markers after processing.
- Panning the map confirms it's actually locked within India's bounding box.

---

## 20. License & Credits

- **YOLOv8 (Ultralytics):** AGPL-3.0 — note this license's copyleft requirements if the project is distributed commercially.
- **OpenStreetMap:** © OpenStreetMap contributors, Open Database License.
- **Bhuvan:** ISRO/NRSC, subject to Bhuvan's terms of use.
- **Leaflet.js:** BSD-2-Clause.
- Recommended project license: MIT (for your own code), while respecting the AGPL terms of the YOLOv8 dependency.
