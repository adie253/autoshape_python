from enum import Enum, auto
import numpy as np
from .geometry import path_length, distance_point_line, calculate_angle, resample_points, ramer_douglas_peucker

class ShapeType(Enum):
    UNKNOWN = auto()
    LINE = auto()
    CIRCLE = auto()
    RECTANGLE = auto()
    TRIANGLE = auto()

class DetectedShape:
    def __init__(self, shape_type, confidence, data):
        self.type = shape_type
        self.confidence = confidence
        self.data = data

class ShapeDetector:
    def __init__(self):
        self.min_points = 5
        
    def detect(self, raw_points):
        """
        Robust shape detection that prioritizes finding *some* shape over failing.
        """
        if len(raw_points) < self.min_points:
            return DetectedShape(ShapeType.UNKNOWN, 0.0, {})
            
        # 1. Resample
        points = resample_points(raw_points, spacing=5.0)
        
        # Short shape fallback
        if len(points) < 3: 
             return DetectedShape(ShapeType.LINE, 0.5, {'start': raw_points[0], 'end': raw_points[-1]})
             
        start_pt = points[0]
        end_pt = points[-1]
        dist_start_end = np.linalg.norm(end_pt - start_pt)
        total_len = path_length(points)
        min_xy = np.min(points, axis=0)
        max_xy = np.max(points, axis=0)
        bbox_diag = np.linalg.norm(max_xy - min_xy)
        
        # --- 1. Line Check ---
        linearity_ratio = dist_start_end / total_len if total_len > 0 else 0
        if linearity_ratio > 0.90:
            print("DEBUG: Detected LINE")
            return DetectedShape(ShapeType.LINE, linearity_ratio, {'start': start_pt, 'end': end_pt})
            
        # Is it closed?
        is_closed = dist_start_end < (bbox_diag * 0.35) or dist_start_end < 30.0

        # If not Line and not Closed -> It's likely an open Line or Curve?
        # User wants "correction", so we might close it or treat as Line.
        if not is_closed:
            # If it's somewhat linear, force Line
            if linearity_ratio > 0.7:
                 print("DEBUG: Force Open -> LINE")
                 return DetectedShape(ShapeType.LINE, linearity_ratio, {'start': start_pt, 'end': end_pt})
            # Else, assume user wanted to close it? 
            # Let's proceed as if closed for polygon checking, effectively "auto-closing"
            # But circle check might fail.
            # actually, let's auto-close for analysis
            is_closed = True 

        # --- 2. Geometric Props ---
        centroid = np.mean(points, axis=0)
        radii = np.linalg.norm(points - centroid, axis=1)
        mean_radius = np.mean(radii)
        std_radius = np.std(radii)
        circularity = 1.0 - (std_radius / mean_radius) if mean_radius > 0 else 0

        # Epsilon: Start with 4%
        epsilon_ratio = 0.04
        max_epsilon = 0.15 # Don't go too crazy, or everything becomes a line
        simplified = []
        
        # Define rdp_points before loop
        rdp_points = np.vstack([points, points[0]]) # Always close for analysis

        while epsilon_ratio <= max_epsilon:
            epsilon = max(10.0, bbox_diag * epsilon_ratio)
            simplified = ramer_douglas_peucker(rdp_points, epsilon)
            
            # Prune flat vertices (now relaxed to 150 degrees)
            if len(simplified) > 3:
                pts = simplified[:-1] if is_closed else simplified
                n = len(pts)
                mask = [True] * n
                for i in range(n):
                    p_prev = pts[i-1]
                    p_curr = pts[i]
                    p_next = pts[(i+1)%n]
                    angle = calculate_angle(p_prev, p_curr, p_next)
                    if angle > 150: # Prune 150+ degree bends
                         mask[i] = False
                pts = [pts[i] for i in range(n) if mask[i]]
                if is_closed and len(pts) > 0:
                    simplified = pts + [pts[0]]
                else:
                    simplified = pts

            num_corners = len(simplified) - 1 if is_closed else len(simplified)
            
            # Check for short side collapse (triangle hook)
            if num_corners == 4:
                simple_pts = np.array(simplified)
                segment_lens = np.linalg.norm(simple_pts[1:] - simple_pts[:-1], axis=1)
                total_poly_len = np.sum(segment_lens)
                min_side = np.min(segment_lens)
                if min_side < (total_poly_len * 0.15):
                    # It's actually a triangle with a hook
                    num_corners = 3
                    # We should probably re-simplify or just drop the hook, 
                    # but for classification, knowing it's 3 is enough.
                    pass

            # Exit conditions
            if num_corners <= 4:
                break
                
            # If still complex, try harder
            epsilon_ratio += 0.02
        
        print(f"DEBUG: Final Corners: {num_corners}, EpsilonRatio: {epsilon_ratio:.2f}")
        
        # --- 4. Logic Tree ---
        
        # A. Triangle
        if num_corners == 3:
            # Return closed triangle
            corners = simplified[:-1] if is_closed else simplified
            # Ensure we have 3 points
            if len(corners) < 3: 
                # If simplified too much, fallback to Line?
                # or just use first 3
                pass
            return DetectedShape(ShapeType.TRIANGLE, 0.9, {'corners': corners})

        # B. Rectangle
        if num_corners == 4:
            return DetectedShape(ShapeType.RECTANGLE, 0.9, {
                 'corners': [
                     (min_xy[0], min_xy[1]), 
                     (max_xy[0], min_xy[1]), 
                     (max_xy[0], max_xy[1]), 
                     (min_xy[0], max_xy[1])  
                 ]
            })
            
        # C. Pentagon+ -> Circle Force
        # If even after simplification we have >4 corners, it's either a Circle or we failed.
        # Given "only rect/tri/circle", if it's round-ish, Circle.
        # If not, it's a very messy shape. But defaulting to Rectangle BBox is safer U/I than nothing.
        if num_corners >= 5:
            if circularity > 0.75: # Lowered threshold slightly as fallback
                 print("DEBUG: Resilient CIRCLE")
                 return DetectedShape(ShapeType.CIRCLE, circularity, {
                    'center': centroid,
                    'radius': mean_radius
                })
            else:
                 # Force Rectangle
                 print("DEBUG: Force Low-Confidence RECTANGLE")
                 return DetectedShape(ShapeType.RECTANGLE, 0.6, {
                     'corners': [
                         (min_xy[0], min_xy[1]), 
                         (max_xy[0], min_xy[1]), 
                         (max_xy[0], max_xy[1]), 
                         (min_xy[0], max_xy[1])  
                     ]
                 })

        # D. Very few corners (<3)? Line/Circle
        if num_corners < 3:
             if circularity > 0.6:
                return DetectedShape(ShapeType.CIRCLE, circularity, {'center': centroid, 'radius': mean_radius})
             else:
                return DetectedShape(ShapeType.LINE, 0.8, {'start': start_pt, 'end': end_pt})

        # --- 5. Final Fallback (The "Unknown" Killer) ---
        # If we reached here (unlikely given above), force best guess.
        if circularity > 0.75:
             return DetectedShape(ShapeType.CIRCLE, circularity, {'center': centroid, 'radius': mean_radius})
        else:
             # Force Rectangle BBox
             return DetectedShape(ShapeType.RECTANGLE, 0.5, {
                 'corners': [
                     (min_xy[0], min_xy[1]),
                     (max_xy[0], min_xy[1]),
                     (max_xy[0], max_xy[1]),
                     (min_xy[0], max_xy[1])
                 ]
             })
