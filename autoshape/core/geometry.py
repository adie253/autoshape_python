import numpy as np

def distance_point_line(px, py, x1, y1, x2, y2):
    """
    Calculate the perpendicular distance from a point (px, py) to a line defined by (x1, y1) and (x2, y2).
    """
    # Normalize line vector
    line_mag = np.hypot(x2 - x1, y2 - y1)
    if line_mag < 1e-6:
        return np.hypot(px - x1, py - y1)
    
    # Cross product of (P - A) and (B - A) / |B - A|
    return np.abs((x2 - x1) * (y1 - py) - (x1 - px) * (y2 - y1)) / line_mag

def calculate_angle(p1, p2, p3):
    """
    Calculate the angle at p2 formed by p1-p2-p3 in degrees.
    """
    a = np.array(p1)
    b = np.array(p2)
    c = np.array(p3)
    
    ba = a - b
    bc = c - b
    
    cosine_angle = np.dot(ba, bc) / (np.linalg.norm(ba) * np.linalg.norm(bc))
    cosine_angle = np.clip(cosine_angle, -1.0, 1.0) # Handle numerical errors
    
    angle = np.arccos(cosine_angle)
    return np.degrees(angle)

def path_length(points):
    """Calculate total length of the path."""
    if len(points) < 2:
        return 0.0
    pts = np.array(points)
    diffs = pts[1:] - pts[:-1]
    return np.sum(np.sqrt(np.sum(diffs**2, axis=1)))

def resample_points(points, spacing=10):
    """
    Resample the stroke to have points at a roughly fixed interval `spacing`.
    """
    if len(points) < 2:
        return points
    
    # Calculate path length
    old_points = np.array(points)
    total_len = path_length(old_points)
    
    if total_len == 0:
        return old_points
        
    # Number of new points
    num_points = max(3, int(total_len / spacing))
    
    # We can use numpy interp for simple resizing effectively if we parameterize by distance
    # 1. Calculate cumulative distance
    dists = np.linalg.norm(old_points[1:] - old_points[:-1], axis=1)
    cum_dists = np.insert(np.cumsum(dists), 0, 0.0)
    
    # 2. Define new distances at fixed intervals
    # We want exact spacing? Or just fixed N?
    # Standard resampling for recognition uses fixed N (e.g. 64) usually.
    # But "spacing" preservation is requested.
    
    new_dists = np.linspace(0, total_len, num_points)
    
    # 3. Interpolate x and y
    new_x = np.interp(new_dists, cum_dists, old_points[:, 0])
    new_y = np.interp(new_dists, cum_dists, old_points[:, 1])
    
    return np.column_stack((new_x, new_y))
            
def ramer_douglas_peucker(points, epsilon):
    """
    Simplifies a path of points using the Ramer-Douglas-Peucker algorithm.
    points: List of (x, y) tuples or numpy array.
    epsilon: Maximum distance threshold.
    Returns: List of points in the simplified path.
    """
    # Find the point with the maximum distance
    dmax = 0.0
    index = 0
    end = len(points) - 1
    
    # Pre-calculate line definition once if possible, but inside loop usually
    # (P_start, P_end)
    p1 = points[0]
    p2 = points[end]
    
    # If Start and End are same, distance is just distance to point
    if np.array_equal(p1, p2):
        dists = np.linalg.norm(points[1:end] - p1, axis=1)
        if len(dists) > 0:
            index = np.argmax(dists) + 1 # +1 offset because sliced
            dmax = dists[index-1]
    else:
        for i in range(1, end):
            d = distance_point_line(points[i][0], points[i][1], p1[0], p1[1], p2[0], p2[1])
            if d > dmax:
                index = i
                dmax = d

    result = []
    # If max distance is greater than epsilon, recursively simplify
    if dmax > epsilon:
        # Recursive call
        rec_results1 = ramer_douglas_peucker(points[:index+1], epsilon)
        rec_results2 = ramer_douglas_peucker(points[index:], epsilon)
        
        # Build the result list
        result = rec_results1[:-1] # Exclude the last point of first result (duplicate)
        result.extend(rec_results2)
    else:
        result = [points[0], points[end]]
        
    return result
