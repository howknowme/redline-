@echo off
rem Starts the full render in its own minimized window, then builds the MP4. Ready frames are kept.
cd /d "%~dp0"
call "Scripts\find_blender.bat"
if errorlevel 1 (
  pause
  exit /b 1
)
start "BSH render" /min "%BPY%" "Scripts\render_manager.py" render --blender "%BLENDER%" %*
echo Render started in a separate window. Progress: Logs\render_status.json, Logs\render_log.txt
timeout /t 8
