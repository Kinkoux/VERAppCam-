"""
macro_runner.py
Executes commands triggered by gestures.

Command format
──────────────
  key:ctrl+shift+esc     → keyboard hotkey (pyautogui)
  media:play_pause       → media control key
  media:volume_up        → volume +
  media:volume_down      → volume -
  media:mute             → mute toggle
  media:next_track       → next track
  media:prev_track       → previous track
  run:notepad.exe        → launch an application
  script:C:/path/to.py   → run a Python script
  type:hello world       → type text
  nothing                → do nothing (placeholder)
"""

import subprocess
import threading
import pyautogui

pyautogui.FAILSAFE = False   # Disable corner-of-screen failsafe in bg apps


# Maps media action names → pyautogui key names
_MEDIA_KEYS = {
    "play_pause":  "playpause",
    "next_track":  "nexttrack",
    "prev_track":  "prevtrack",
    "stop":        "stop",
    "volume_up":   "volumeup",
    "volume_down": "volumedown",
    "mute":        "volumemute",
}


class MacroRunner:
    """Thread-safe command executor."""

    def execute(self, command: str):
        """Parse and run a command string. Called from any thread."""
        command = command.strip()
        if not command or command == "nothing":
            return
        # Run in a thread so gesture detection isn't blocked
        threading.Thread(target=self._run, args=(command,), daemon=True).start()

    def _run(self, command: str):
        try:
            if command.startswith("key:"):
                self._do_key(command[4:])

            elif command.startswith("media:"):
                self._do_media(command[6:])

            elif command.startswith("run:"):
                self._do_run(command[4:])

            elif command.startswith("script:"):
                self._do_script(command[7:])

            elif command.startswith("type:"):
                self._do_type(command[5:])

            else:
                print(f"[Macro] Unknown command format: {command!r}")

        except Exception as e:
            print(f"[Macro] Error executing '{command}': {e}")

    # ── Command handlers ──────────────────────────────────────────────────

    def _do_key(self, keys_str: str):
        """Press a keyboard shortcut, e.g. 'ctrl+shift+esc' or 'win+d'."""
        # pyautogui.hotkey doesn't support 'win'; map it to 'winleft'
        keys = [k.strip().replace("win", "winleft") for k in keys_str.split("+")]
        pyautogui.hotkey(*keys)
        print(f"[Macro] Key: {'+'.join(keys)}")

    def _do_media(self, action: str):
        key = _MEDIA_KEYS.get(action)
        if key:
            pyautogui.press(key)
            print(f"[Macro] Media: {action}")
        else:
            print(f"[Macro] Unknown media action: {action!r}")

    def _do_run(self, app: str):
        subprocess.Popen(app, shell=True)
        print(f"[Macro] Run: {app}")

    def _do_script(self, path: str):
        subprocess.Popen(f'python "{path}"', shell=True)
        print(f"[Macro] Script: {path}")

    def _do_type(self, text: str):
        pyautogui.write(text, interval=0.04)
        print(f"[Macro] Type: {text!r}")
