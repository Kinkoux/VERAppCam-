"""
main.py
Entry point for Gesture Macro Board.
Run with:  python main.py
"""

import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore    import Qt

from config_manager import ConfigManager
from tray_app       import TrayApp


def main():
    # Enable high-DPI scaling before constructing QApplication
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    # Keep running when all windows are closed (tray app pattern)
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName("GestureMacroBoard")

    config = ConfigManager("config.json")
    tray   = TrayApp(config)
    tray.show()

    print("[VERA] Gesture Macro Board started. Check your system tray.")
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
