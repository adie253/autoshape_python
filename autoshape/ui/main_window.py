import sys
from PyQt6.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget, QFileDialog, QMessageBox
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtCore import Qt

from .canvas import DrawingCanvas
from .toolbar import AutoShapeToolbar
from .styles import DARK_THEME

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        
        self.setWindowTitle("AutoShape - Intelligent Whiteboard")
        self.resize(1000, 700)
        
        # Set central widget layout
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.process_layout = QVBoxLayout(self.central_widget)
        self.process_layout.setContentsMargins(0, 0, 0, 0)
        self.process_layout.setSpacing(0)
        
        # Toolbar
        self.toolbar_widget = AutoShapeToolbar()
        self.process_layout.addWidget(self.toolbar_widget)
        
        # Canvas
        self.canvas = DrawingCanvas()
        self.process_layout.addWidget(self.canvas)
        
        # Connect Signals
        self.toolbar_widget.undo_signal.connect(self.canvas.undo)
        self.toolbar_widget.clear_signal.connect(self.canvas.clear_canvas)
        self.toolbar_widget.autocorrect_toggled.connect(self.canvas.set_auto_correct)
        self.toolbar_widget.save_signal.connect(self.save_image)
        
    def save_image(self):
        file_path, _ = QFileDialog.getSaveFileName(self, "Save Board", "", "PNG Files (*.png);;JPEG Files (*.jpg)")
        if file_path:
            # Grab canvas content
            pixmap = self.canvas.grab()
            if pixmap.save(file_path):
                self.statusBar().showMessage(f"Saved to {file_path}", 3000)
            else:
                QMessageBox.warning(self, "Error", "Failed to save image.")

def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion") # Good interaction base
    app.setStyleSheet(DARK_THEME)
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
