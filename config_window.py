"""
config_window.py
Dark-themed PyQt5 config editor.
  • Table of gesture → command bindings (editable inline)
  • Enable/disable checkboxes
  • Settings panel (camera, hold time, cooldown, confidence)
  • Save / Reset buttons
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QLabel, QCheckBox, QSlider, QSpinBox, QDoubleSpinBox,
    QGroupBox, QFormLayout, QHeaderView, QMessageBox, QLineEdit,
    QSizePolicy, QAbstractItemView, QTabWidget, QComboBox, QColorDialog,
    QFrame,
)
from PyQt5.QtCore  import Qt, pyqtSignal
from PyQt5.QtGui   import QColor, QFont, QPalette

_TEXT     = "#e0e0e0"
_TEXT_DIM = "#666666"
_BORDER   = "#222222"


def _dim(hex_color: str, factor: float = 0.45) -> str:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"#{int(r*factor):02x}{int(g*factor):02x}{int(b*factor):02x}"


def _panel(bg: str) -> str:
    h = bg.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"#{min(r+10,255):02x}{min(g+10,255):02x}{min(b+10,255):02x}"


def _row_alt(bg: str) -> str:
    h = bg.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"#{min(r+22,255):02x}{min(g+22,255):02x}{min(b+22,255):02x}"


def make_stylesheet(accent: str = "#00e08a", bg: str = "#0d0d0d") -> str:
    dim    = _dim(accent)
    panel  = _panel(bg)
    rowalt = _row_alt(bg)
    return f"""
QWidget {{
    background-color: {bg};
    color: {_TEXT};
    font-family: "Consolas", "Courier New", monospace;
    font-size: 13px;
}}
QTabWidget::pane {{ border: 1px solid {_BORDER}; }}
QTabBar::tab {{
    background: {panel};
    color: {_TEXT_DIM};
    padding: 6px 18px;
    border: 1px solid {_BORDER};
    border-bottom: none;
}}
QTabBar::tab:selected {{ color: {accent}; border-top: 1px solid {accent}; }}
QTableWidget {{
    background: {panel};
    gridline-color: {_BORDER};
    border: 1px solid {_BORDER};
    alternate-background-color: {rowalt};
}}
QTableWidget::item {{ padding: 4px 8px; }}
QTableWidget::item:selected {{ background: {dim}; color: white; }}
QHeaderView::section {{
    background: {bg};
    color: {accent};
    padding: 6px;
    border: 1px solid {_BORDER};
    font-size: 11px;
    letter-spacing: 1px;
}}
QPushButton {{
    background: {panel};
    color: {accent};
    border: 1px solid {dim};
    border-radius: 4px;
    padding: 6px 18px;
}}
QPushButton:hover  {{ background: {dim}; color: white; }}
QPushButton:pressed {{ background: {accent}; color: black; }}
QPushButton#danger {{ color: #e05050; border-color: #5a1010; }}
QPushButton#danger:hover {{ background: #5a1010; color: white; }}
QPushButton#swatch {{
    border-radius: 3px;
    padding: 0px;
    border: 2px solid {_BORDER};
}}
QPushButton#swatch:hover {{ border-color: {accent}; }}
QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox {{
    background: {panel};
    border: 1px solid {_BORDER};
    color: {_TEXT};
    padding: 4px;
    border-radius: 3px;
}}
QLineEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus {{ border-color: {accent}; }}
QCheckBox::indicator {{
    width: 16px; height: 16px;
    border: 1px solid {dim};
    border-radius: 3px;
    background: {panel};
}}
QCheckBox::indicator:checked {{ background: {accent}; border-color: {accent}; }}
QGroupBox {{
    border: 1px solid {_BORDER};
    border-radius: 4px;
    margin-top: 12px;
    padding-top: 8px;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: 10px;
    color: {accent};
    font-size: 11px;
    letter-spacing: 2px;
}}
QLabel#hint {{ color: {_TEXT_DIM}; font-size: 11px; }}
QFrame#divider {{ background: {_BORDER}; }}
"""

FINGER_LABELS = ["👍 Thumb", "☝️ Index", "🖕 Middle", "💍 Ring", "🤙 Pinky"]


FINGER_LABELS = ["👍 Thumb", "☝️ Index", "🖕 Middle", "💍 Ring", "🤙 Pinky"]


class ConfigWindow(QWidget):
    config_saved = pyqtSignal()

    def __init__(self, config_manager):
        super().__init__()
        self.config = config_manager
        self._row_keys: list[str] = []
        self._accent = config_manager.accent_color
        self._bg     = config_manager.bg_color
        self._setup_ui()
        self._load_table()
        self._load_settings()
        self._load_theme()

    # ── UI Construction ───────────────────────────────────────────────────
    def _setup_ui(self):
        self.setWindowTitle("VERA — Gesture Macro Board  [config]")
        self.setMinimumSize(800, 580)
        self._apply_stylesheet()

        root = QVBoxLayout(self)
        root.setSpacing(0)
        root.setContentsMargins(12, 12, 12, 12)

        self._header = QLabel("⬡  GESTURE MACRO BOARD")
        self._header.setFont(QFont("Consolas", 16, QFont.Bold))
        self._header.setStyleSheet(f"color:{self._accent}; letter-spacing:3px; padding:8px 0;")
        root.addWidget(self._header)

        self._tabs = QTabWidget()
        self._tabs.addTab(self._build_gesture_tab(),  "GESTURES")
        self._tabs.addTab(self._build_settings_tab(), "SETTINGS")
        self._tabs.addTab(self._build_theme_tab(),    "THEME")
        self._tabs.addTab(self._build_help_tab(),     "HELP")
        root.addWidget(self._tabs)

        bar = QHBoxLayout()
        bar.setContentsMargins(0, 10, 0, 0)

        self._status_lbl = QLabel("Ready.")
        self._status_lbl.setStyleSheet(f"color:{_TEXT_DIM}; font-size:11px;")
        bar.addWidget(self._status_lbl)
        bar.addStretch()

        btn_reset = QPushButton("Reset Defaults")
        btn_reset.setObjectName("danger")
        btn_reset.clicked.connect(self._reset_defaults)
        bar.addWidget(btn_reset)

        btn_save = QPushButton("Save")
        btn_save.clicked.connect(self._save)
        bar.addWidget(btn_save)

        root.addLayout(bar)

    def _build_gesture_tab(self) -> QWidget:
        w = QWidget()
        vl = QVBoxLayout(w)
        vl.setContentsMargins(0, 8, 0, 0)

        hint = QLabel(
            "Edit the COMMAND column. Format examples:  "
            "key:ctrl+c   media:play_pause   run:notepad.exe   script:C:/foo.py   type:hello"
        )
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        vl.addWidget(hint)

        self._table = QTableWidget()
        self._table.setColumnCount(4)
        self._table.setHorizontalHeaderLabels(["GESTURE", "FINGERS", "COMMAND", "ON"])
        self._table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self._table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self._table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self._table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self._table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self._table.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.SelectedClicked)
        self._table.verticalHeader().setVisible(False)
        self._table.setAlternatingRowColors(True)
        vl.addWidget(self._table)
        return w

    def _build_settings_tab(self) -> QWidget:
        w = QWidget()
        fl = QFormLayout(w)
        fl.setContentsMargins(20, 20, 20, 20)
        fl.setSpacing(12)

        self._cam_spin = QSpinBox()
        self._cam_spin.setRange(0, 9)
        self._cam_spin.setToolTip("Camera index (0 = default webcam)")
        fl.addRow("Camera index", self._cam_spin)

        self._hold_spin = QDoubleSpinBox()
        self._hold_spin.setRange(0.3, 5.0)
        self._hold_spin.setSingleStep(0.1)
        self._hold_spin.setSuffix(" s")
        self._hold_spin.setToolTip("How long to hold a gesture before it fires")
        fl.addRow("Hold duration", self._hold_spin)

        self._cool_spin = QDoubleSpinBox()
        self._cool_spin.setRange(0.5, 10.0)
        self._cool_spin.setSingleStep(0.5)
        self._cool_spin.setSuffix(" s")
        self._cool_spin.setToolTip("Minimum seconds between consecutive triggers")
        fl.addRow("Cooldown", self._cool_spin)

        self._conf_spin = QDoubleSpinBox()
        self._conf_spin.setRange(0.3, 1.0)
        self._conf_spin.setSingleStep(0.05)
        self._conf_spin.setToolTip("MediaPipe detection confidence threshold")
        fl.addRow("Confidence", self._conf_spin)

        self._preview_cb = QCheckBox("Show live preview window")
        fl.addRow("", self._preview_cb)

        return w

    def _build_theme_tab(self) -> QWidget:
        w = QWidget()
        vl = QVBoxLayout(w)
        vl.setContentsMargins(24, 24, 24, 24)
        vl.setSpacing(20)

        # ── Accent color ──────────────────────────────────────────────────
        accent_row = QHBoxLayout()
        lbl = QLabel("Accent color")
        lbl.setFixedWidth(160)
        accent_row.addWidget(lbl)

        self._accent_swatch = QPushButton()
        self._accent_swatch.setObjectName("swatch")
        self._accent_swatch.setFixedSize(48, 28)
        self._accent_swatch.setToolTip("Click to pick accent color")
        self._accent_swatch.clicked.connect(self._pick_accent)
        accent_row.addWidget(self._accent_swatch)

        self._accent_lbl = QLabel()
        self._accent_lbl.setStyleSheet(f"color:{_TEXT_DIM}; font-size:11px; padding-left:8px;")
        accent_row.addWidget(self._accent_lbl)
        accent_row.addStretch()
        vl.addLayout(accent_row)

        # ── Background color ──────────────────────────────────────────────
        bg_row = QHBoxLayout()
        lbl2 = QLabel("Background color")
        lbl2.setFixedWidth(160)
        bg_row.addWidget(lbl2)

        self._bg_swatch = QPushButton()
        self._bg_swatch.setObjectName("swatch")
        self._bg_swatch.setFixedSize(48, 28)
        self._bg_swatch.setToolTip("Click to pick background color")
        self._bg_swatch.clicked.connect(self._pick_bg)
        bg_row.addWidget(self._bg_swatch)

        self._bg_lbl = QLabel()
        self._bg_lbl.setStyleSheet(f"color:{_TEXT_DIM}; font-size:11px; padding-left:8px;")
        bg_row.addWidget(self._bg_lbl)
        bg_row.addStretch()
        vl.addLayout(bg_row)

        # ── Divider ───────────────────────────────────────────────────────
        div = QFrame()
        div.setObjectName("divider")
        div.setFixedHeight(1)
        vl.addWidget(div)

        # ── Preset swatches ───────────────────────────────────────────────
        preset_lbl = QLabel("PRESETS")
        preset_lbl.setStyleSheet(f"color:{_TEXT_DIM}; font-size:11px; letter-spacing:2px;")
        vl.addWidget(preset_lbl)

        presets = [
            ("#00e08a", "#0d0d0d", "Green  (default)"),
            ("#00b4ff", "#0a0f1a", "Cyan Blue"),
            ("#ff4f7b", "#130a0e", "Neon Pink"),
            ("#ff9900", "#0f0a00", "Amber"),
            ("#aa88ff", "#0d0a16", "Purple"),
            ("#ffffff", "#0d0d0d", "White"),
        ]
        for accent, bg, name in presets:
            row = QHBoxLayout()
            btn_a = QPushButton()
            btn_a.setObjectName("swatch")
            btn_a.setFixedSize(28, 22)
            btn_a.setStyleSheet(f"background:{accent}; border:1px solid #333;")
            btn_b = QPushButton()
            btn_b.setObjectName("swatch")
            btn_b.setFixedSize(28, 22)
            btn_b.setStyleSheet(f"background:{bg}; border:1px solid #333;")
            lbl_p = QLabel(name)
            apply_btn = QPushButton("Apply")
            apply_btn.setFixedWidth(70)
            _a, _b = accent, bg
            apply_btn.clicked.connect(lambda _, a=_a, b=_b: self._apply_preset(a, b))
            row.addWidget(btn_a)
            row.addWidget(btn_b)
            row.addWidget(lbl_p)
            row.addStretch()
            row.addWidget(apply_btn)
            vl.addLayout(row)

        hint = QLabel("Changes take effect immediately. Press Save to persist.")
        hint.setObjectName("hint")
        vl.addWidget(hint)
        vl.addStretch()
        return w

    def _build_help_tab(self) -> QWidget:
        w = QWidget()
        vl = QVBoxLayout(w)
        vl.setContentsMargins(20, 20, 20, 20)

        lines = [
            ("COMMAND FORMAT", ""),
            ("key:<hotkey>",         "e.g.  key:ctrl+c   key:win+d   key:alt+f4"),
            ("media:play_pause",     "Toggle media playback"),
            ("media:volume_up/down", "System volume"),
            ("media:next_track",     "Next / previous track"),
            ("media:mute",           "Mute toggle"),
            ("run:<app>",            "e.g.  run:notepad.exe   run:chrome.exe"),
            ("script:<path>",        "e.g.  script:C:/scripts/my_script.py"),
            ("type:<text>",          "Types text using pyautogui"),
            ("nothing",              "No operation (placeholder)"),
            ("", ""),
            ("FINGER PATTERN",       "[Thumb, Index, Middle, Ring, Pinky]  1=extended  0=bent"),
            ("", ""),
            ("TIPS", ""),
            ("Hold duration",        "Increase to reduce accidental triggers"),
            ("Cooldown",             "Increase if the same command fires twice"),
            ("Preview window",       "Double-click the preview to hide it"),
        ]
        for key, val in lines:
            row = QHBoxLayout()
            k   = QLabel(key)
            k.setFixedWidth(220)
            k.setStyleSheet(f"color:{self._accent}; font-weight:bold;" if key else "")
            v   = QLabel(val)
            v.setStyleSheet(f"color:{_TEXT_DIM};")
            row.addWidget(k)
            row.addWidget(v)
            row.addStretch()
            vl.addLayout(row)
        vl.addStretch()
        return w

    # ── Data loading ──────────────────────────────────────────────────────
    def _load_table(self):
        gestures = self.config.gestures
        self._table.setRowCount(len(gestures))
        self._row_keys = []

        for row, (key, g) in enumerate(gestures.items()):
            self._row_keys.append(key)

            # Col 0: Gesture name + emoji (read-only)
            name_item = QTableWidgetItem(f"{g.get('emoji','')}  {g.get('name', key)}")
            name_item.setFlags(name_item.flags() & ~Qt.ItemIsEditable)
            name_item.setForeground(QColor(self._accent))
            self._table.setItem(row, 0, name_item)

            # Col 1: Finger pattern (read-only, visual)
            pattern = g.get("fingers", [0,0,0,0,0])
            dots    = "".join("●" if f else "○" for f in pattern)
            pat_item = QTableWidgetItem(dots)
            pat_item.setFlags(pat_item.flags() & ~Qt.ItemIsEditable)
            pat_item.setFont(QFont("Consolas", 13))
            pat_item.setForeground(QColor(_TEXT_DIM))
            self._table.setItem(row, 1, pat_item)

            # Col 2: Command (editable)
            cmd_item = QTableWidgetItem(g.get("command", "nothing"))
            self._table.setItem(row, 2, cmd_item)

            # Col 3: Enabled checkbox widget
            cb_widget = QWidget()
            cb_layout = QHBoxLayout(cb_widget)
            cb_layout.setAlignment(Qt.AlignCenter)
            cb_layout.setContentsMargins(0,0,0,0)
            cb = QCheckBox()
            cb.setChecked(g.get("enabled", True))
            cb_layout.addWidget(cb)
            self._table.setCellWidget(row, 3, cb_widget)

    def _load_settings(self):
        s = self.config.settings
        self._cam_spin.setValue(s.get("camera_index", 0))
        self._hold_spin.setValue(s.get("hold_duration", 1.2))
        self._cool_spin.setValue(s.get("cooldown", 2.5))
        self._conf_spin.setValue(s.get("confidence", 0.75))
        self._preview_cb.setChecked(s.get("show_preview", True))

    def _load_theme(self):
        self._accent = self.config.accent_color
        self._bg     = self.config.bg_color
        self._update_swatches()

    def _update_swatches(self):
        self._accent_swatch.setStyleSheet(
            f"background:{self._accent}; border:2px solid #444; border-radius:3px;")
        self._accent_lbl.setText(self._accent.upper())
        self._bg_swatch.setStyleSheet(
            f"background:{self._bg}; border:2px solid #444; border-radius:3px;")
        self._bg_lbl.setText(self._bg.upper())

    def _apply_stylesheet(self):
        self.setStyleSheet(make_stylesheet(self._accent, self._bg))

    def _pick_accent(self):
        color = QColorDialog.getColor(QColor(self._accent), self, "Pick Accent Color")
        if color.isValid():
            self._accent = color.name()
            self._live_theme_update()

    def _pick_bg(self):
        color = QColorDialog.getColor(QColor(self._bg), self, "Pick Background Color")
        if color.isValid():
            self._bg = color.name()
            self._live_theme_update()

    def _apply_preset(self, accent: str, bg: str):
        self._accent = accent
        self._bg     = bg
        self._live_theme_update()

    def _live_theme_update(self):
        """Immediately repaint the window with new colors."""
        self._update_swatches()
        self._apply_stylesheet()
        self._header.setStyleSheet(
            f"color:{self._accent}; letter-spacing:3px; padding:8px 0;")
        # Update table accent color on visible rows
        for row in range(self._table.rowCount()):
            item = self._table.item(row, 0)
            if item:
                item.setForeground(QColor(self._accent))

    # ── Save / Reset ──────────────────────────────────────────────────────
    def _save(self):
        gestures = self.config.gestures
        for row, key in enumerate(self._row_keys):
            cmd_item = self._table.item(row, 2)
            if cmd_item:
                gestures[key]["command"] = cmd_item.text().strip()
            cb_widget = self._table.cellWidget(row, 3)
            if cb_widget:
                cb = cb_widget.findChild(QCheckBox)
                if cb:
                    gestures[key]["enabled"] = cb.isChecked()
        self.config.set("gestures", gestures)

        self.config.update_setting("camera_index",    self._cam_spin.value())
        self.config.update_setting("hold_duration",   self._hold_spin.value())
        self.config.update_setting("cooldown",        self._cool_spin.value())
        self.config.update_setting("confidence",      self._conf_spin.value())
        self.config.update_setting("show_preview",    self._preview_cb.isChecked())
        self.config.update_setting("accent_color",    self._accent)
        self.config.update_setting("bg_color",        self._bg)

        self._status_lbl.setText("✓ Saved")
        self.config_saved.emit()

    def _reset_defaults(self):
        reply = QMessageBox.question(
            self, "Reset",
            "Reset all gestures and settings to defaults?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            self.config.reset_to_defaults()
            self._load_table()
            self._load_settings()
            self._load_theme()
            self._live_theme_update()
            self._status_lbl.setText("✓ Reset to defaults")
            self.config_saved.emit()
