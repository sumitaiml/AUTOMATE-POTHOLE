import os
import cv2
import datetime
import numpy as np
from sqlalchemy.orm import Session

# Import backend modules
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

import database
import models
import gps_utils
import clustering
from inference import PotholeDetector

def generate_dummy_gpx(file_path):
    print("Generating dummy GPX file...")
    start_time = datetime.datetime.now(datetime.timezone.utc)
    
    # Coordinates centered near Mathura, India
    base_lat = 27.4924
    base_lon = 77.6737
    
    gpx_content = """<?xml version="1.0" encoding="UTF-8"?>
<gpx version="1.1" creator="Dummy GPX Generator" xmlns="http://www.topografix.com/GPX/1/1">
  <trk>
    <name>Test Route Mathura</name>
    <trkseg>"""
    
    for i in range(120): # 120 points, 1 point per second = 2 minutes
        time_str = (start_time + datetime.timedelta(seconds=i)).strftime("%Y-%m-%dT%H:%M:%SZ")
        lat = base_lat + (i * 0.00002) # gradual movement
        lon = base_lon + (i * 0.00002)
        gpx_content += f"""
      <trkpt lat="{lat:.6f}" lon="{lon:.6f}">
        <time>{time_str}</time>
      </trkpt>"""
      
    gpx_content += """
    </trkseg>
  </trk>
</gpx>"""
    
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(gpx_content)
    print(f"GPX file saved to {file_path}")

def generate_dummy_video(file_path):
    print("Generating dummy MP4 video...")
    # Create a 3-second (90 frames at 30 fps) dummy video using black frames
    width, height = 640, 480
    fps = 30
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(file_path, fourcc, fps, (width, height))
    
    for i in range(90):
        # Generate black frame
        frame = np.zeros((height, width, 3), dtype=np.uint8)
        
        # Add frame count text to visually see progress
        cv2.putText(frame, f"Frame {i}", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        out.write(frame)
        
    out.release()
    print(f"Video file saved to {file_path}")

def verify_pipeline():
    print("=== STARTING END-TO-END PIPELINE VERIFICATION ===")
    
    # Initialize DB schema
    database.Base.metadata.create_all(bind=database.engine)
    
    # Create scratch folder inside workspace
    scratch_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scratch')
    os.makedirs(scratch_dir, exist_ok=True)
    
    video_path = os.path.join(scratch_dir, "test_video.mp4")
    gpx_path = os.path.join(scratch_dir, "test_route.gpx")
    
    generate_dummy_gpx(gpx_path)
    generate_dummy_video(video_path)
    
    # Parse GPX
    print("Step 1: Parsing GPX...")
    gpx_points = gps_utils.parse_gpx(gpx_path)
    print(f"GPX Points Parsed: {len(gpx_points)}")
    assert len(gpx_points) > 0, "GPX parsing failed"
    
    # Run Detector
    print("Step 2: Running YOLO Pothole Inference (Simulation Mode)...")
    detector = PotholeDetector(model_path="best.pt", confidence_threshold=0.5)
    
    # Sample every 5 frames for faster testing
    raw_detections = detector.detect_potholes_in_video(video_path, sample_rate=5)
    print(f"Raw detections found: {len(raw_detections)}")
    
    # Match GPS timestamps
    print("Step 3: Correlating detections to GPS timestamps...")
    geotagged_detections = []
    video_start_time = gpx_points[0]['time']
    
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
                'source_video': "test_video.mp4"
            })
            
    print(f"Geotagged Detections: {len(geotagged_detections)}")
    
    # Run DBSCAN Clustering
    print("Step 4: Merging close-proximity duplicates (DBSCAN)...")
    clustered_potholes = clustering.cluster_detections(geotagged_detections, eps=0.00007, min_samples=1)
    print(f"Deduplicated Potholes: {len(clustered_potholes)}")
    
    # Write to DB
    print("Step 5: Storing records in SQLite database...")
    db: Session = database.SessionLocal()
    
    # Clear old test entries
    db.query(models.Pothole).filter(models.Pothole.source_video == "test_video.mp4").delete()
    db.commit()
    
    db_entries = []
    for p in clustered_potholes:
        pothole_entry = models.Pothole(
            lat=p['lat'],
            lon=p['lon'],
            confidence=p['confidence'],
            detected_at=p['detected_at'],
            image_path=p['image_path'],
            source_video=p['source_video'],
            status="unverified"
        )
        db.add(pothole_entry)
        db_entries.append(pothole_entry)
        
    db.commit()
    print(f"Successfully stored {len(db_entries)} records.")
    
    # Retrieve and verify database records
    db_records = db.query(models.Pothole).filter(models.Pothole.source_video == "test_video.mp4").all()
    print(f"Verified Database Count: {len(db_records)}")
    assert len(db_records) == len(clustered_potholes), "Database persistence mismatch"
    
    # Print sample
    if db_records:
        rec = db_records[0]
        print(f"Sample Record: Lat={rec.lat:.6f}, Lon={rec.lon:.6f}, Conf={rec.confidence:.2f}, Time={rec.detected_at}, Path={rec.image_path}")
        
    db.close()
    
    # Clean up test files
    os.remove(video_path)
    os.remove(gpx_path)
    print("=== PIPELINE VERIFICATION COMPLETED SUCCESSFULLY ===")

if __name__ == '__main__':
    verify_pipeline()
