import numpy as np
from sklearn.cluster import DBSCAN
from typing import List, Dict

def cluster_detections(
    detections: List[Dict], 
    eps: float = 0.00007, 
    min_samples: int = 1
) -> List[Dict]:
    """
    Groups nearby detections of the same physical pothole using DBSCAN.
    For each cluster:
      - Computes the average latitude and longitude coordinates.
      - Retains the maximum confidence score.
      - Keeps the earliest timestamp of detection.
      - Retains the image path of the highest-confidence detection.
      
    If min_samples > 1, noise detections (label -1) are preserved as individual, 
    single-frame detections so we do not accidentally discard them.
    """
    if not detections:
        return []
        
    # Extract coordinate array: shape (N, 2)
    coords = np.array([[d['lat'], d['lon']] for d in detections])
    
    # Run DBSCAN (eps=0.00007 corresponds to ~7-8 meters)
    db = DBSCAN(eps=eps, min_samples=min_samples, metric='euclidean').fit(coords)
    labels = db.labels_
    
    merged_potholes = []
    unique_labels = set(labels)
    
    for label in unique_labels:
        # Handle noise points separately: each noise point is kept as a unique pothole
        if label == -1:
            noise_indices = np.where(labels == -1)[0]
            for idx in noise_indices:
                det = detections[idx]
                merged_potholes.append({
                    'lat': det['lat'],
                    'lon': det['lon'],
                    'confidence': det['confidence'],
                    'detected_at': det['detected_at'],
                    'image_path': det.get('image_path'),
                    'source_video': det.get('source_video'),
                    'status': 'unverified'
                })
            continue
            
        # Extract detections for the current cluster
        cluster_indices = np.where(labels == label)[0]
        cluster_dets = [detections[idx] for idx in cluster_indices]
        
        # Calculate mean latitude and longitude
        avg_lat = float(np.mean([d['lat'] for d in cluster_dets]))
        avg_lon = float(np.mean([d['lon'] for d in cluster_dets]))
        
        # Keep maximum confidence score
        max_conf = float(max([d['confidence'] for d in cluster_dets]))
        
        # Keep the earliest detection timestamp
        earliest_time = min([d['detected_at'] for d in cluster_dets])
        
        # Keep the image path corresponding to the highest confidence detection
        best_det = max(cluster_dets, key=lambda d: d['confidence'])
        best_image_path = best_det.get('image_path')
        
        merged_potholes.append({
            'lat': avg_lat,
            'lon': avg_lon,
            'confidence': max_conf,
            'detected_at': earliest_time,
            'image_path': best_image_path,
            'source_video': cluster_dets[0].get('source_video'),
            'status': 'unverified'
        })
        
    return merged_potholes
