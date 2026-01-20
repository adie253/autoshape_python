import sys
import os
import numpy as np

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__))))

from autoshape.core.shape_detector import ShapeDetector, ShapeType

def generate_circle_points(center, radius, num_points=20, noise=0.0):
    angles = np.linspace(0, 2*np.pi, num_points)
    points = []
    for theta in angles:
        x = center[0] + radius * np.cos(theta) + np.random.uniform(-noise, noise)
        y = center[1] + radius * np.sin(theta) + np.random.uniform(-noise, noise)
        points.append((x, y))
    return points

def generate_line_points(start, end, num_points=20, noise=0.0):
    points = []
    for t in np.linspace(0, 1, num_points):
        x = start[0] + (end[0] - start[0]) * t + np.random.uniform(-noise, noise)
        y = start[1] + (end[1] - start[1]) * t + np.random.uniform(-noise, noise)
        points.append((x, y))
    return points

def generate_polygon_points(corners, num_points_per_edge=20, noise=0.0):
    points = []
    for i in range(len(corners)):
        start = corners[i]
        end = corners[(i + 1) % len(corners)] # Wrap around
        segment = generate_line_points(start, end, num_points_per_edge, noise)
        points.extend(segment)
    return points

def test_detection():
    detector = ShapeDetector()
    
    print("Testing Line Detection...")
    line_pts = generate_line_points((0,0), (100,100), noise=0.5)
    result = detector.detect(line_pts)
    print(f"Result: {result.type} (Confidence: {result.confidence:.2f})")
    if result.type != ShapeType.LINE:
        print(f"FAILED: Expected LINE, got {result.type}")
    assert result.type == ShapeType.LINE
    
    print("\nTesting Circle Detection...")
    circle_pts = generate_circle_points((50,50), 30, num_points=60, noise=0.5)
    result = detector.detect(circle_pts)
    print(f"Result: {result.type} (Confidence: {result.confidence:.2f})")
    if result.type != ShapeType.CIRCLE:
        print(f"FAILED: Expected CIRCLE, got {result.type}")
    assert result.type == ShapeType.CIRCLE

    print("\nTesting Rectangle Detection...")
    rect_corners = [(10,10), (10,60), (60,60), (60,10)]
    rect_pts = generate_polygon_points(rect_corners, noise=0.5)
    result = detector.detect(rect_pts)
    print(f"Result: {result.type} (Num Corners: {len(result.data.get('corners', []))})")
    if result.type != ShapeType.RECTANGLE:
        print(f"FAILED: Expected RECTANGLE, got {result.type}")
    assert result.type == ShapeType.RECTANGLE

    print("\nTesting Triangle Detection...")
    tri_corners = [(10,10), (50,80), (90,10)]
    tri_pts = generate_polygon_points(tri_corners, noise=0.5)
    result = detector.detect(tri_pts)
    print(f"Result: {result.type} (Num Corners: {len(result.data.get('corners', []))})")
    if result.type != ShapeType.TRIANGLE:
        print(f"FAILED: Expected TRIANGLE, got {result.type}")
    assert result.type == ShapeType.TRIANGLE
    
    print("\nAll tests passed!")

if __name__ == "__main__":
    test_detection()
