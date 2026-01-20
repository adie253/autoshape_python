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

        # --- 3. Corner Detection (RDP) ---
        rdp_points = np.vstack([points, points[0]]) # Always close for analysis
        
        # Epsilon: Increased to 4.0% to be robust against "wobbly lines"
        epsilon = max(10.0, bbox_diag * 0.04) 
        simplified = ramer_douglas_peucker(rdp_points, epsilon)
        
        # Clean up simplified polygon: remove corners that are effectively straight lines
        # (RDP should do this, but sometimes leaves slight bends)
        # Also check for very short segments (hooks)
        
        # Calculate segments lengths
        simple_pts = np.array(simplified)
        segment_lens = np.linalg.norm(simple_pts[1:] - simple_pts[:-1], axis=1)
        total_poly_len = np.sum(segment_lens)
        
        # Count "significant" corners
        # A corner is significant if the segment following it is > 10% of total perimeter?
        # Filter out vertices that are start of distinctively short segments
        significant_indices = []
        for i, length in enumerate(segment_lens):
             if length > (total_poly_len * 0.08): # 8% threshold
                 significant_indices.append(i)
        
        # Recount corners based on significant segments
        # (This logic is approximate. Better: RDP output is usually trustable with high Epsilon)
        num_corners = len(simplified) - 1
        
        # refinement: if 4 corners but one side is tiny (<5%), duplicate it's a triangle
        if num_corners == 4:
            min_side = np.min(segment_lens)
            if min_side < (total_poly_len * 0.10):
                print(f"DEBUG: 4 corners but min_side small ({min_side:.1f}). Treating as TRIANGLE.")
                num_corners = 3

        print(f"DEBUG: Corners: {num_corners}, Circularity: {circularity:.3f}")

        # --- 4. Logic Tree ---
        
        # A. Triangle
        if num_corners == 3:
            return DetectedShape(ShapeType.TRIANGLE, 0.9, {'corners': simplified[:-1]})

        # B. Rectangle
        if num_corners == 4:
            return DetectedShape(ShapeType.RECTANGLE, 0.9, {'corners': simplified[:-1]})
            
        # C. Pentagon/Hexagon/Messy -> Decide Circle vs Rectangle
        if num_corners >= 5:
            # Stricter circularity for "Circle" (> 0.88)
            if circularity > 0.88:
                 print("DEBUG: 5+ corners + High circularity -> CIRCLE")
                 return DetectedShape(ShapeType.CIRCLE, circularity, {
                    'center': centroid,
                    'radius': mean_radius
                })
            else:
                 # If not very circular, assume it's a messy RECTANGLE (or Polygon)
                 # Since we only support Rect/Tri/Circ/Line, Rect is the best fallback for "blobby polygon"
                 print("DEBUG: 5+ corners + Low circularity -> Force RECTANGLE")
                 # We need 4 corners for the UI to draw a rect. 
                 # We can take the bounding box of the shape?
                 # Or just return the simplified corners and let UI handle? 
                 # UI expects 'corners' to be used? The prompt implies "corrects to perfect geometric figures".
                 # Returning RECTANGLE with >4 corners might break UI drawing if it assumes 4.
                 # Let's calculate the Bounding Box corners.
                 return DetectedShape(ShapeType.RECTANGLE, 0.6, {
                     'corners': [
                         (min_xy[0], min_xy[1]),
                         (max_xy[0], min_xy[1]),
                         (max_xy[0], max_xy[1]),
                         (min_xy[0], max_xy[1])
                     ]
                 })

        # D. Very few corners (<3)?
        # Likely a flat shape or excessive smoothing. 
        # If circularity is decent, Circle. Else Line.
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
