import os
import shutil
import uuid
import datetime
from fastapi import FastAPI, UploadFile, File, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

# Import backend modules directly
import database
import models
import gps_utils
import clustering
from inference import PotholeDetector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOADS_DIR = os.path.join(BASE_DIR, "uploads")
os.makedirs(UPLOADS_DIR, exist_ok=True)

# Create database tables if they do not exist
database.Base.metadata.create_all(bind=database.engine)

app = FastAPI(
    title="Automated Pothole Mapper API",
    description="Backend API for running YOLOv8 pothole inference on dashcam videos, matching with GPX data, and rendering on Leaflet."
)

# Enable CORS for local testing and production deployment
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins for local dev; restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static folder to serve cropped pothole detection thumbnails
static_dir = os.path.join(BASE_DIR, "static")
os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")

# Instantiate PotholeDetector
detector = PotholeDetector(model_path="best.pt", confidence_threshold=0.5)

@app.get("/", status_code=status.HTTP_200_OK)
@app.get("/health", status_code=status.HTTP_200_OK)
def health_check():
    """Health check endpoint for deployment platforms and status verification."""
    return {
        "status": "ok",
        "service": "Automated Pothole Mapper API",
        "mode": "simulation" if detector.is_simulation else "inference"
    }

@app.post("/process-video", status_code=status.HTTP_200_OK)
async def process_video(
    video: UploadFile = File(...),
    gpx: UploadFile = File(...),
    db: Session = Depends(database.get_db)
):
    """
    Accepts an uploaded driving video (.mp4) and matching telemetry GPS file (.gpx).
    Runs YOLOv8 model inference on sampled frames, correlates detections with GPS times,
    applies DBSCAN deduplication, and stores unique potholes in the database.
    """
    # Create unique file paths for temporary storage of uploaded files
    run_id = uuid.uuid4().hex
    video_ext = os.path.splitext(video.filename)[1] or ".mp4"
    gpx_ext = os.path.splitext(gpx.filename)[1] or ".gpx"
    
    temp_video_path = os.path.join(UPLOADS_DIR, f"{run_id}_video{video_ext}")
    temp_gpx_path = os.path.join(UPLOADS_DIR, f"{run_id}_gps{gpx_ext}")
    
    try:
        # Save video file
        with open(temp_video_path, "wb") as buffer:
            shutil.copyfileobj(video.file, buffer)
            
        # Save GPX file
        with open(temp_gpx_path, "wb") as buffer:
            shutil.copyfileobj(gpx.file, buffer)
            
        # 1. Parse GPX telemetry
        gpx_points = gps_utils.parse_gpx(temp_gpx_path)
        if not gpx_points:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or empty GPX telemetry file."
            )
            
        # 2. Run YOLOv8 / simulation inference on sampled frames
        # Frame sample rate is set to 10 (every 10th frame) by default
        raw_detections = detector.detect_potholes_in_video(temp_video_path, sample_rate=10)
        
        # 3. Match frame offset times to GPX coordinates
        geotagged_detections = []
        video_start_time = gpx_points[0]['time']  # Assume video starts at first GPX coordinate
        
        for det in raw_detections:
            matched_gps = gps_utils.get_gps_for_timestamp(
                gpx_points,
                frame_offset_seconds=det['offset_seconds'],
                video_start_time=video_start_time
            )
            
            if matched_gps:
                geotagged_detections.append({
                    'lat': matched_gps['lat'],
                    'lon': matched_gps['lon'],
                    'confidence': det['confidence'],
                    'detected_at': matched_gps['time'],
                    'image_path': det['image_path'],
                    'source_video': video.filename
                })
                
        # 4. Deduplicate close-proximity detections using DBSCAN (eps ~ 7-8m)
        clustered_potholes = clustering.cluster_detections(
            geotagged_detections, 
            eps=0.00007, 
            min_samples=1
        )
        
        # 5. Store unique potholes to the database
        db_entries = []
        for p in clustered_potholes:
            pothole_entry = models.Pothole(
                lat=p['lat'],
                lon=p['lon'],
                confidence=p['confidence'],
                detected_at=p['detected_at'],
                image_path=p['image_path'],
                source_video=p['source_video'],
                status=p['status']
            )
            db.add(pothole_entry)
            db_entries.append(pothole_entry)
            
        db.commit()
        return {
            "status": "done",
            "detections_found": len(db_entries)
        }
        
    except HTTPException as he:
        raise he
    except Exception as e:
        print(f"Error occurred during video processing pipeline: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An unexpected error occurred during processing: {str(e)}"
        )
    finally:
        # Clean up uploaded video and GPX files
        if os.path.exists(temp_video_path):
            os.remove(temp_video_path)
        if os.path.exists(temp_gpx_path):
            os.remove(temp_gpx_path)

@app.get("/potholes", status_code=status.HTTP_200_OK)
def get_potholes(db: Session = Depends(database.get_db)):
    """
    Returns a list of all deduplicated pothole detections saved in the database.
    """
    potholes = db.query(models.Pothole).all()
    result = []
    for p in potholes:
        result.append({
            "id": p.id,
            "lat": p.lat,
            "lon": p.lon,
            "confidence": p.confidence,
            "detected_at": p.detected_at.isoformat() if p.detected_at else None,
            "image_path": p.image_path,
            "source_video": p.source_video,
            "status": p.status
        })
    return result

@app.delete("/potholes/{pothole_id}", status_code=status.HTTP_200_OK)
def delete_pothole(pothole_id: int, db: Session = Depends(database.get_db)):
    """
    Allows verification/removal of a pothole detection by its unique ID.
    """
    pothole = db.query(models.Pothole).filter(models.Pothole.id == pothole_id).first()
    if not pothole:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Pothole with ID {pothole_id} not found."
        )
    db.delete(pothole)
    db.commit()
    return {"status": "deleted", "id": pothole_id}
