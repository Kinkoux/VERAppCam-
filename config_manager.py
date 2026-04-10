"""
config_manager.py
Loads, saves, and provides access to gesture_macro/config.json.
"""
import os
import sys
import json
from pathlib import Path
from copy import deepcopy

DEFAULT_CONFIG = {
    "gestures": {
        "fist":        {"name": "Fist",        "emoji": "✊",  "fingers": [0,0,0,0,0], "command": "media:play_pause", "enabled": True, "description": "Close all fingers"},
        "point":       {"name": "Point",       "emoji": "☝️",  "fingers": [0,1,0,0,0], "command": "media:volume_up",  "enabled": True, "description": "Extend index finger only"},
        "peace":       {"name": "Peace",       "emoji": "✌️",  "fingers": [0,1,1,0,0], "command": "media:volume_down","enabled": True, "description": "Extend index and middle"},
        "three":       {"name": "Three",       "emoji": "🤟",  "fingers": [0,1,1,1,0], "command": "media:next_track", "enabled": True, "description": "Index, middle, ring"},
        "four":        {"name": "Four",        "emoji": "🖖",  "fingers": [0,1,1,1,1], "command": "media:prev_track", "enabled": True, "description": "All except thumb"},
        "open_hand":   {"name": "Open Hand",   "emoji": "🖐️", "fingers": [1,1,1,1,1], "command": "key:win+shift+s", "enabled": True, "description": "All fingers extended"},
        "thumbs_up":   {"name": "Thumbs Up",   "emoji": "👍",  "fingers": [1,0,0,0,0], "command": "media:mute",       "enabled": True, "description": "Only thumb extended"},
        "pinky":       {"name": "Pinky",       "emoji": "🤙",  "fingers": [0,0,0,0,1], "command": "key:ctrl+z",       "enabled": True, "description": "Only pinky extended"},
        "swipe_left":  {"name": "Swipe Left",  "emoji": "⟵",  "type": "swipe",         "command": "media:next_track", "enabled": True, "description": "Swipe right-to-left (sagdan sola)"},
        "swipe_right": {"name": "Swipe Right", "emoji": "⟶",  "type": "swipe",         "command": "media:prev_track", "enabled": True, "description": "Swipe left-to-right (soldan saga)"},
    },
    "settings": {
        "camera_index":    0,
        "hold_duration":   1.2,
        "cooldown":        2.5,
        "confidence":      0.75,
        "show_preview":    True,
        "preview_opacity": 0.85,
        "start_minimized": True,
        "accent_color":    "#00e08a",
        "bg_color":        "#0d0d0d",
    }
}


def _config_dir() -> Path:
    """Return the directory where config.json should live.
    When frozen by PyInstaller this is next to the .exe, otherwise next to this file."""
    if getattr(sys, 'frozen', False):
        return Path(os.path.dirname(sys.executable))
    return Path(os.path.dirname(os.path.abspath(__file__)))


class ConfigManager:
    def __init__(self, path: str = "config.json"):
        self.path = _config_dir() / path
        self._data: dict = {}
        self.load()

    # ── I/O ──────────────────────────────────────────────────────────────
    def load(self):
        if self.path.exists():
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    self._data = json.load(f)
                return
            except Exception as e:
                print(f"[Config] Failed to load config.json: {e}. Using defaults.")
        self._data = deepcopy(DEFAULT_CONFIG)
        self.save()

    def save(self):
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[Config] Save failed: {e}")

    def reset_to_defaults(self):
        self._data = deepcopy(DEFAULT_CONFIG)
        self.save()

    # ── Accessors ─────────────────────────────────────────────────────────
    def get(self, key: str, default=None):
        return self._data.get(key, default)

    def set(self, key: str, value):
        self._data[key] = value
        self.save()

    # ── Gesture helpers ───────────────────────────────────────────────────
    @property
    def gestures(self) -> dict:
        return self._data.get("gestures", {})

    @property
    def settings(self) -> dict:
        return self._data.get("settings", {})

    def update_gesture_command(self, gesture_key: str, command: str):
        if gesture_key in self._data["gestures"]:
            self._data["gestures"][gesture_key]["command"] = command
            self.save()

    def toggle_gesture(self, gesture_key: str, enabled: bool):
        if gesture_key in self._data["gestures"]:
            self._data["gestures"][gesture_key]["enabled"] = enabled
            self.save()

    def update_setting(self, key: str, value):
        self._data.setdefault("settings", {})[key] = value
        self.save()

    @property
    def accent_color(self) -> str:
        return self._data.get("settings", {}).get("accent_color", "#00e08a")

    @property
    def bg_color(self) -> str:
        return self._data.get("settings", {}).get("bg_color", "#0d0d0d")

    def match_fingers(self, finger_states: list) -> str | None:
        """Return gesture key if finger_states matches any enabled static gesture, else None.
        Swipe gestures (no 'fingers' key) are intentionally skipped here."""
        for key, g in self.gestures.items():
            if "fingers" not in g:
                continue
            if g.get("enabled", True) and g["fingers"] == finger_states:
                return key
        return None
