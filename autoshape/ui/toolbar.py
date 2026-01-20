from PyQt6.QtWidgets import QToolBar, QPushButton, QLabel, QCheckBox, QWidget, QHBoxLayout, QSpacerItem, QSizePolicy
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QIcon, QAction

class AutoShapeToolbar(QToolBar):
    # Signals to Main Window
    undo_signal = pyqtSignal()
    clear_signal = pyqtSignal()
    save_signal = pyqtSignal()
    autocorrect_toggled = pyqtSignal(bool)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMovable(False)
        self.setFloatable(False)
        
        # We can use standard text buttons for simplicity if icons aren't available,
        # or minimal logic.
        
        # Tools Container
        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setContentsMargins(5, 5, 5, 5)
        
        # Label
        title = QLabel("AutoShape")
        title.setStyleSheet("font-weight: bold; font-size: 16px; color: #007acc; margin-right: 15px;")
        layout.addWidget(title)
        
        # Auto-correct Toggle
        self.chk_autocorrect = QCheckBox("Auto-Correct")
        self.chk_autocorrect.setChecked(True)
        self.chk_autocorrect.toggled.connect(self.autocorrect_toggled.emit)
        self.chk_autocorrect.setStyleSheet("margin-right: 15px;")
        layout.addWidget(self.chk_autocorrect)
        
        # Undo
        self.btn_undo = QPushButton("Undo")
        self.btn_undo.setShortcut("Ctrl+Z")
        self.btn_undo.clicked.connect(self.undo_signal.emit)
        layout.addWidget(self.btn_undo)
        
        # Clear
        self.btn_clear = QPushButton("Clear")
        self.btn_clear.clicked.connect(self.clear_signal.emit)
        layout.addWidget(self.btn_clear)
        
        # Save
        self.btn_save = QPushButton("Save Image")
        self.btn_save.setShortcut("Ctrl+S")
        self.btn_save.clicked.connect(self.save_signal.emit)
        layout.addWidget(self.btn_save)
        
        # Spacer
        layout.addSpacerItem(QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum))
        
        self.addWidget(container)
