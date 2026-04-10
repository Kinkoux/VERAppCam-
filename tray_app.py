"""
tray_app.py
System-tray icon that ties GestureThread, MacroRunner, PreviewWindow,
and ConfigWindow together.
"""

from PyQt5.QtWidgets import (
    QSystemTrayIcon, QMenu, QAction, QApplication, QMessageBox,
)
from PyQt5.QtGui     import QIcon, QPixmap, QColor, QPainter, QFont
from PyQt5.QtCore    import Qt, pyqtSlot

from gesture_thread  import GestureThread
from macro_runner    import MacroRunner
from preview_window  import PreviewWindow
from config_window   import ConfigWindow


def _make_icon(color: str = "#00e08a", letter: str = "V") -> QIcon:
    """Generate a simple coloured letter icon at runtime (no PNG needed)."""
    px = QPixmap(64, 64)
    px.fill(Qt.transparent)
    p = QPainter(px)
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QColor("#0d0d0d"))
    p.setPen(QColor(color))
    p.drawEllipse(2, 2, 60, 60)
    p.setPen(QColor(color))
    font = QFont("Consolas", 30, QFont.Bold)
    p.setFont(font)
    p.drawText(px.rect(), Qt.AlignCenter, letter)
    p.end()
    return QIcon(px)


class TrayApp(QSystemTrayIcon):
    def __init__(self, config_manager):
        accent = config_manager.accent_color
        self._ICON_ON  = _make_icon(accent,    "V")
        self._ICON_OFF = _make_icon("#444444", "V")
        self._ICON_ERR = _make_icon("#e05050", "!")
        super().__init__(self._ICON_OFF)
        self.config   = config_manager
        self._macro   = MacroRunner()
        self._engine  = GestureThread(config_manager, self._macro)
        self._preview = PreviewWindow(config_manager)
        self._cfg_win = None   # lazy-created

        self._engine_running = False
        self._last_status    = ""

        self._build_menu()
        self._connect_signals()

        self.setToolTip("VERA — Gesture Macro Board\nIdle")

        # Auto-start if configured
        if config_manager.settings.get("start_minimized", True):
            self._start_engine()

    # ── Menu ──────────────────────────────────────────────────────────────
    def _build_menu(self):
        menu = QMenu()
        menu.setStyleSheet("""
            QMenu {
                background: #111;
                color: #e0e0e0;
                border: 1px solid #222;
                font-family: Consolas;
                font-size: 13px;
            }
            QMenu::item:selected { background: #00664488; color: white; }
            QMenu::separator { height: 1px; background: #222; margin: 4px 0; }
        """)

        self._act_toggle = QAction("⏸  Pause Engine", self)
        self._act_toggle.triggered.connect(self._toggle_engine)
        menu.addAction(self._act_toggle)

        menu.addSeparator()

        act_preview = QAction("📷  Toggle Preview Window", self)
        act_preview.triggered.connect(self._toggle_preview)
        menu.addAction(act_preview)

        act_config = QAction("⚙  Configure…", self)
        act_config.triggered.connect(self._open_config)
        menu.addAction(act_config)

        menu.addSeparator()

        act_quit = QAction("✕  Quit", self)
        act_quit.triggered.connect(self._quit)
        menu.addAction(act_quit)

        self.setContextMenu(menu)
        self.activated.connect(self._on_activated)

    # ── Signals ───────────────────────────────────────────────────────────
    def _connect_signals(self):
        self._engine.running_changed.connect(self._on_running_changed)
        self._engine.status_changed.connect(self._on_status_changed)
        self._engine.gesture_triggered.connect(self._on_gesture_triggered)
        self._engine.frame_ready.connect(self._preview.update_frame)

    # ── Engine control ────────────────────────────────────────────────────
    def _start_engine(self):
        self._engine.start_engine()
        if self.config.settings.get("show_preview", True):
            self._preview.show()

    def _stop_engine(self):
        self._engine.stop_engine()
        self._preview.hide()

    def _toggle_engine(self):
        if self._engine_running:
            self._stop_engine()
        else:
            self._start_engine()

    # ── Slots ─────────────────────────────────────────────────────────────
    @pyqtSlot(bool)
    def _on_running_changed(self, running: bool):
        self._engine_running = running
        self.setIcon(self._ICON_ON if running else self._ICON_OFF)
        self._act_toggle.setText("⏸  Pause Engine" if running else "▶  Start Engine")

    @pyqtSlot(str)
    def _on_status_changed(self, text: str):
        self._last_status = text
        self.setToolTip(f"VERA — Gesture Macro Board\n{text}")

    @pyqtSlot(str, str)
    def _on_gesture_triggered(self, gesture_key: str, command: str):
        g      = self.config.gestures.get(gesture_key, {})
        label  = f"{g.get('emoji','')} {g.get('name', gesture_key)}"
        self.showMessage(
            "Gesture Triggered",
            f"{label}\n→ {command}",
            QSystemTrayIcon.Information,
            2000,
        )

    def _toggle_preview(self):
        if self._preview.isVisible():
            self._preview.hide()
        else:
            self._preview.show()

    def _open_config(self):
        if self._cfg_win is None:
            self._cfg_win = ConfigWindow(self.config)
            self._cfg_win.config_saved.connect(self._on_config_saved)
        self._cfg_win.show()
        self._cfg_win.raise_()

    @pyqtSlot()
    def _on_config_saved(self):
        self.config.load()
        # Rebuild tray icon with new accent color
        accent = self.config.accent_color
        self._ICON_ON = _make_icon(accent, "V")
        if self._engine_running:
            self.setIcon(self._ICON_ON)
        # Update preview window border
        self._preview.apply_theme(accent)
        if self._engine_running:
            self._stop_engine()
            from PyQt5.QtCore import QTimer
            QTimer.singleShot(500, self._start_engine)

    def _on_activated(self, reason):
        if reason == QSystemTrayIcon.DoubleClick:
            self._open_config()

    def _quit(self):
        self._stop_engine()
        self._engine.wait(2000)
        QApplication.quit()
