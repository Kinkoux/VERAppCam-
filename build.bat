@echo off
echo [VERA] Installing PyInstaller...
python -m pip install pyinstaller --quiet

echo [VERA] Building VERA.exe...
pyinstaller ^
  --name VERA ^
  --noconsole ^
  --onedir ^
  --add-data "hand_landmarker.task;." ^
  --icon NONE ^
  main.py

echo.
echo [VERA] Copying config.json to dist folder...
copy /Y config.json dist\VERA\config.json

echo.
echo [VERA] Done! Your app is at:  dist\VERA\VERA.exe
echo        config.json is next to the exe - edit it to change gestures/settings.
pause
