import numpy as np
from autoshape.core.shape_detector import ShapeDetector, ShapeType
from autoshape.ui.main_window import main # Just to ensure path is right if needed, but relative imports in detector work

def generate_circle_points(center, radius, num_points=60, noise=0.0):
    angles = np.linspace(0, 2*np.pi, num_points)
    points = []
    for theta in angles:
        x = center[0] + radius * np.cos(theta) + np.random.uniform(-noise, noise)
        y = center[1] + radius * np.sin(theta) + np.random.uniform(-noise, noise)
        points.append((x, y))
    return points

detector = ShapeDetector()
circle_pts = generate_circle_points((50,50), 30, num_points=60, noise=0.5)

print(f"Generated {len(circle_pts)} points")
result = detector.detect(circle_pts)
print(f"Result: {result.type}")
print("Done")
