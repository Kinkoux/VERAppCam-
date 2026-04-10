"""
preview_window.py
A small always-on-top floating window that shows the live webcam feed
with gesture landmarks and HUD overlays drawn by GestureThread.
"""

import numpy as np
from PyQt5.QtWidgets import QWidget, QLabel, QVBoxLayout
from PyQt5.QtCore    import Qt, pyqtSlot, QSize
from PyQt5.QtGui     import QImage, QPixmap


class PreviewWindow(QWidget):
    """Floating semi-transparent camera preview."""

    def __init__(self, config_manager):
        super().__init__()
        self.config = config_manager
        self._setup_ui()

    def _setup_ui(self):
        s = self.config.settings

        # Window flags: always on top, no taskbar entry, frameless
        self.setWindowFlags(
            Qt.WindowStaysOnTopHint |
            Qt.Tool |
            Qt.FramelessWindowHint
        )
        self.setAttribute(Qt.WA_TranslucentBackground)

        opacity = s.get("preview_opacity", 0.85)
        self.setWindowOpacity(opacity)

        self.setFixedSize(320, 240)
        self.move(20, 20)   # top-left corner by default

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self._label = QLabel()
        self._label.setAlignment(Qt.AlignCenter)
        accent = self.config.accent_color
        self._label.setStyleSheet(f"""
            QLabel {{
                background: #0a0a0a;
                border: 1px solid {accent};
                border-radius: 6px;
            }}
        """)
        layout.addWidget(self._label)

        # Allow dragging the window
        self._drag_pos = None

    # ── Draggable frameless window ────────────────────────────────────────
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.LeftButton and self._drag_pos:
            self.move(event.globalPos() - self._drag_pos)

    def mouseReleaseEvent(self, event):
        self._drag_pos = None

    def mouseDoubleClickEvent(self, event):
        """Double-click to hide the preview window."""
        self.hide()

    def apply_theme(self, accent: str):
        self._label.setStyleSheet(f"""
            QLabel {{
                background: #0a0a0a;
                border: 1px solid {accent};
                border-radius: 6px;
            }}
        """)

    # ── Frame slot ────────────────────────────────────────────────────────
    @pyqtSlot(np.ndarray)
    def update_frame(self, frame: np.ndarray):
        """Convert OpenCV BGR frame to QPixmap and display it."""
        if not self.isVisible():
            return
        try:
            rgb   = frame[:, :, ::-1].copy()   # BGR → RGB
            h, w, ch = rgb.shape
            qimg  = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888)
            pix   = QPixmap.fromImage(qimg).scaled(
                        320, 240,
                        Qt.KeepAspectRatio,
                        Qt.SmoothTransformation
                    )
            self._label.setPixmap(pix)
        except Exception:
            pass
