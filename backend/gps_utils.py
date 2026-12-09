import gpxpy
import datetime
import bisect
from typing import List, Dict, Optional

def parse_gpx(file_path: str) -> List[Dict]:
    """
    Parses a GPX file and returns a list of points sorted by time.
    Each point is a dict: {'lat': float, 'lon': float, 'time': datetime}
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            gpx = gpxpy.parse(f)
    except Exception as e:
        print(f"Error parsing GPX file: {e}")
        return []
        
    points = []
    for track in gpx.tracks:
        for segment in track.segments:
            for point in segment.points:
                if point.time is not None:
                    # Keep timezone info if present (usually UTC in GPX)
                    points.append({
                        'lat': point.latitude,
                        'lon': point.longitude,
                        'time': point.time
                    })
                    
    # Sort points chronologically
    points.sort(key=lambda p: p['time'])
    return points

def get_gps_for_timestamp(
    gpx_points: List[Dict], 
    frame_offset_seconds: float, 
    video_start_time: Optional[datetime.datetime] = None
) -> Optional[Dict]:
    """
    Matches a video frame's timestamp (relative offset in seconds) to the nearest GPX point.
    If video_start_time is not provided, it defaults to the timestamp of the first GPX point.
    """
    if not gpx_points:
        return None
        
    if video_start_time is None:
        video_start_time = gpx_points[0]['time']
        
    # Ensure target_time has the same timezone awareness as the GPX times
    target_time = video_start_time + datetime.timedelta(seconds=frame_offset_seconds)
    
    # Binary search for the insertion point to find the closest timestamp
    keys = [p['time'] for p in gpx_points]
    idx = bisect.bisect_left(keys, target_time)
    
    if idx == 0:
        closest_point = gpx_points[0]
    elif idx == len(gpx_points):
        closest_point = gpx_points[-1]
    else:
        # Check time difference between the point before and after the index
        p1 = gpx_points[idx - 1]
        p2 = gpx_points[idx]
        
        diff1 = abs((p1['time'] - target_time).total_seconds())
        diff2 = abs((p2['time'] - target_time).total_seconds())
        
        closest_point = p1 if diff1 < diff2 else p2
        
    return {
        'lat': closest_point['lat'],
        'lon': closest_point['lon'],
        'time': closest_point['time']
    }
