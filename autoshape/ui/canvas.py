from PyQt6.QtWidgets import QWidget
from PyQt6.QtGui import QPainter, QPen, QColor, QPainterPath
from PyQt6.QtCore import Qt, QPoint
import numpy as np
from ..core.shape_detector import ShapeDetector, ShapeType

class DrawingCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        self.shape_detector = ShapeDetector()
        
        # State
        self.is_drawing = False
        self.current_points = [] # List of tuples (x, y)
        self.shapes = [] # List of committed shapes (DetectedShape objects)
        self.auto_correct = True
        
        # Appearance
        self.pen_color = QColor("#ffffff")
        self.pen_width = 3
        
        # Background
        self.setAttribute(Qt.WidgetAttribute.WA_StaticContents)
        
    def set_auto_correct(self, enabled):
        self.auto_correct = enabled
        
    def clear_canvas(self):
        self.shapes = []
        self.current_points = []
        self.update()
        
    def undo(self):
        if self.shapes:
            self.shapes.pop()
            self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.is_drawing = True
            self.current_points = [(event.position().x(), event.position().y())]
            self.update()
            
    def mouseMoveEvent(self, event):
        if self.is_drawing:
            # Capture more frequent points
            self.current_points.append((event.position().x(), event.position().y()))
            self.update()
            
    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.is_drawing:
            self.is_drawing = False
            
            if len(self.current_points) > 2:
                if self.auto_correct:
                    # Run detection
                    detected = self.shape_detector.detect(self.current_points)
                    if detected.type != ShapeType.UNKNOWN:
                        self.shapes.append(detected)
                    else:
                        # Keep as freehand if recognition fails? Or smooth it?
                        # For now, let's store it as a "polyline" or "raw" shape if unknown
                        # Wrapper for raw lines
                        from ..core.shape_detector import DetectedShape
                        self.shapes.append(DetectedShape(ShapeType.UNKNOWN, 0.0, {'points': self.current_points}))
                else:
                    # Store as raw
                    from ..core.shape_detector import DetectedShape
                    self.shapes.append(DetectedShape(ShapeType.UNKNOWN, 0.0, {'points': self.current_points}))
            
            self.current_points = []
            self.update()
            
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Draw committed shapes
        painter.setPen(QPen(self.pen_color, self.pen_width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        
        for shape in self.shapes:
            self.draw_shape(painter, shape)
            
        # Draw current stroke
        if self.current_points:
            painter.setPen(QPen(self.pen_color, 2, Qt.PenStyle.DashLine)) # Draw thinner/dashed while drawing? Or just solid.
            path = QPainterPath()
            path.moveTo(self.current_points[0][0], self.current_points[0][1])
            for x, y in self.current_points[1:]:
                path.lineTo(x, y)
            painter.drawPath(path)
            
    def draw_shape(self, painter, shape):
        # Dispatch based on type
        if shape.type == ShapeType.LINE:
            start = shape.data['start']
            end = shape.data['end']
            painter.drawLine(int(start[0]), int(start[1]), int(end[0]), int(end[1]))
            
        elif shape.type == ShapeType.CIRCLE:
            center = shape.data['center']
            radius = shape.data['radius']
            painter.drawEllipse(QPoint(int(center[0]), int(center[1])), int(radius), int(radius))
            
        elif shape.type == ShapeType.RECTANGLE or shape.type == ShapeType.TRIANGLE:
            corners = shape.data['corners']
            if corners:
                path = QPainterPath()
                path.moveTo(corners[0][0], corners[0][1])
                for c in corners[1:]:
                    path.lineTo(c[0], c[1])
                path.closeSubpath()
                painter.drawPath(path)
                
        else: # UNKNOWN / Freehand
            points = shape.data.get('points', [])
            if len(points) > 1:
                path = QPainterPath()
                path.moveTo(points[0][0], points[0][1])
                for x, y in points[1:]:
                    path.lineTo(x, y)
                painter.drawPath(path)
