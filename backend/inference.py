import os
import cv2
import random
import time
from typing import List, Dict
from ultralytics import YOLO

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# Serve images statically via FastAPI
DETECTIONS_DIR = os.path.join(BASE_DIR, "static", "detections")
os.makedirs(DETECTIONS_DIR, exist_ok=True)

class PotholeDetector:
    def __init__(self, model_path: str = "best.pt", confidence_threshold: float = 0.5):
        self.confidence_threshold = confidence_threshold
        self.model_path = os.path.join(BASE_DIR, model_path)
        self.is_simulation = False
        self.model = None
        
        if os.path.exists(self.model_path):
            print(f"Loading custom YOLOv8 model from: {self.model_path}")
            try:
                self.model = YOLO(self.model_path)
            except Exception as e:
                print(f"Error loading custom weights. Falling back to simulation. Error: {e}")
                self.is_simulation = True
        else:
            print(f"Custom weights not found at {self.model_path}. Running in DEMO/SIMULATION mode.")
            self.is_simulation = True
            
        # If in simulation mode, try loading generic yolov8n to verify package installation works,
        # but we will manually generate simulated detections.
        if self.is_simulation:
            try:
                self.model = YOLO("yolov8n.pt")
                print("Loaded yolov8n.pt for verification.")
            except Exception as e:
                print(f"Could not load generic yolov8n.pt: {e}")

    def detect_potholes_in_video(self, video_path: str, sample_rate: int = 10) -> List[Dict]:
        """
        Reads a video, samples frames every `sample_rate` frames, runs YOLOv8 or simulation,
        and saves cropped detection images to the static files directory.
        
        Returns a list of dictionaries with frame offset, confidence, and image path metadata.
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            print(f"Error: Could not open video file {video_path}")
            return []
            
        fps = cap.get(cv2.CAP_PROP_FPS)
        if fps <= 0:
            fps = 30.0  # Safe default if metadata reading fails
            
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        video_filename = os.path.basename(video_path)
        
        detections = []
        frame_idx = 0
        
        print(f"Processing video '{video_filename}': {total_frames} frames @ {fps} FPS.")
        print(f"Sampling rate: every {sample_rate}th frame. Mode: {'Simulation' if self.is_simulation else 'Inference'}")
        
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
                
            if frame_idx % sample_rate == 0:
                offset_seconds = frame_idx / fps
                
                if self.is_simulation:
                    # Simulation Mode: Generates synthetic detections along the route
                    # Simulate a pothole detection roughly every 45 sampled frames (but offset from 0)
                    if frame_idx > 0 and frame_idx % 45 == 0:
                        conf = round(random.uniform(0.60, 0.94), 2)
                        timestamp_sec = int(time.time())
                        thumb_filename = f"sim_pothole_{timestamp_sec}_{frame_idx}.jpg"
                        thumb_filepath = os.path.join(DETECTIONS_DIR, thumb_filename)
                        
                        h, w, _ = frame.shape
                        # Generate a mock bounding box in the bottom center/front of the road view
                        xmin, ymin = int(w * 0.35), int(h * 0.65)
                        xmax, ymax = int(w * 0.65), int(h * 0.85)
                        
                        # Draw simulated bounding box on the thumbnail frame
                        annotated_frame = frame.copy()
                        cv2.rectangle(annotated_frame, (xmin, ymin), (xmax, ymax), (0, 0, 255), 3)
                        cv2.putText(
                            annotated_frame, 
                            f"Pothole {int(conf*100)}%", 
                            (xmin, ymin - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 
                            0.7, 
                            (0, 0, 255), 
                            2
                        )
                        
                        cv2.imwrite(thumb_filepath, annotated_frame)
                        
                        detections.append({
                            'frame_index': frame_idx,
                            'offset_seconds': offset_seconds,
                            'confidence': conf,
                            'image_path': f"/static/detections/{thumb_filename}"
                        })
                else:
                    # Real YOLO Inference Mode
                    if self.model:
                        results = self.model(frame, conf=self.confidence_threshold, verbose=False)
                        for result in results:
                            boxes = result.boxes
                            for i, box in enumerate(boxes):
                                class_id = int(box.cls[0])
                                # Custom trained YOLO classes: 0 is pothole
                                if class_id == 0:
                                    conf = float(box.conf[0])
                                    xyxy = box.xyxy[0].tolist()  # [xmin, ymin, xmax, ymax]
                                    
                                    h, w, _ = frame.shape
                                    xmin, ymin, xmax, ymax = map(int, xyxy)
                                    
                                    # Pad the crop box slightly
                                    xmin = max(0, xmin - 15)
                                    ymin = max(0, ymin - 15)
                                    xmax = min(w, xmax + 15)
                                    ymax = min(h, ymax + 15)
                                    
                                    crop_img = frame[ymin:ymax, xmin:xmax]
                                    
                                    timestamp_sec = int(time.time())
                                    thumb_filename = f"pothole_{timestamp_sec}_{frame_idx}_{i}.jpg"
                                    thumb_filepath = os.path.join(DETECTIONS_DIR, thumb_filename)
                                    cv2.imwrite(thumb_filepath, crop_img)
                                    
                                    detections.append({
                                        'frame_index': frame_idx,
                                        'offset_seconds': offset_seconds,
                                        'confidence': conf,
                                        'image_path': f"/static/detections/{thumb_filename}"
                                    })
            
            frame_idx += 1
            
        cap.release()
        print(f"Finished processing. Generated {len(detections)} raw detections.")
        return detections
