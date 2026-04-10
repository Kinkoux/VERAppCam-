# ⬡ VERA — Gesture Macro Board

Control your PC with hand gestures via webcam.
Built with MediaPipe + PyQt5.

---

## Setup

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Run
```bash
python main.py
```

A **V** icon appears in your system tray. The engine starts automatically.

---

## Default Gestures

| Gesture       | Fingers (T I M R P) | Default Command     |
|---------------|----------------------|---------------------|
| ✊ Fist        | 0 0 0 0 0            | media:play_pause    |
| ☝️ Point       | 0 1 0 0 0            | media:volume_up     |
| ✌️ Peace       | 0 1 1 0 0            | media:volume_down   |
| 🤟 Three       | 0 1 1 1 0            | media:next_track    |
| 🖖 Four        | 0 1 1 1 1            | media:prev_track    |
| 🖐️ Open Hand   | 1 1 1 1 1            | key:win+shift+s     |
| 👍 Thumbs Up   | 1 0 0 0 0            | media:mute          |
| 🤙 Pinky       | 0 0 0 0 1            | key:ctrl+z          |

T=Thumb, I=Index, M=Middle, R=Ring, P=Pinky

---

## Command Formats

| Format                  | Example                          | Action               |
|-------------------------|----------------------------------|----------------------|
| `key:<hotkey>`          | `key:ctrl+c`                     | Keyboard shortcut    |
| `media:play_pause`      |                                  | Toggle media         |
| `media:volume_up/down`  |                                  | Volume control       |
| `media:mute`            |                                  | Mute toggle          |
| `media:next_track`      |                                  | Next track           |
| `media:prev_track`      |                                  | Previous track       |
| `run:<app>`             | `run:notepad.exe`                | Launch application   |
| `script:<path>`         | `script:C:/scripts/toggle.py`    | Run a Python script  |
| `type:<text>`           | `type:Hello World`               | Type text            |
| `nothing`               |                                  | No action            |

---

## Configuration

Double-click the tray icon or right-click → **Configure…**

- **GESTURES tab**: Edit command column, toggle gestures on/off
- **SETTINGS tab**: Camera index, hold duration, cooldown, confidence
- **HELP tab**: Full command reference

---

## Tips

- **Hold duration** (default 1.2s): how long to hold a gesture before it fires.
  Increase this to reduce accidental triggers.
- **Cooldown** (default 2.5s): minimum gap between consecutive triggers of the same gesture.
- **Preview window**: drag it anywhere on screen. Double-click to hide.
- **Multiple cameras**: change Camera Index in Settings (0 = default, 1 = secondary, etc.)
- **OBS integration**: bind a gesture to `key:ctrl+shift+f12` (your OBS hotkey)
- **Startup**: add a shortcut to `main.py` in your Windows Startup folder
  (`Win+R` → `shell:startup`)

---

## Extending

Add a new gesture in `config.json`:
```json
"thumbs_down": {
  "name": "Thumbs Down",
  "emoji": "👎",
  "fingers": [0, 0, 0, 0, 0],
  "command": "run:taskkill /f /im chrome.exe",
  "enabled": true,
  "description": "Thumb down, all others bent"
}
```

The finger array must be unique from all other enabled gestures.

---

## Requirements

- Windows 10/11 (media keys use Windows API)
- Python 3.10+
- Webcam
