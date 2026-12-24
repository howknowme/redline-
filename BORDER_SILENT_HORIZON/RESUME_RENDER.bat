@echo off
rem Continues with missing or damaged frames only.
cd /d "%~dp0"
call "Scripts\find_blender.bat"
if errorlevel 1 (
  pause
  exit /b 1
)
start "BSH render" /min "%BPY%" "Scripts\render_manager.py" render --blender "%BLENDER%" %*
echo Render resumed in a separate window. Progress: Logs\render_status.json, Logs\render_log.txt
timeout /t 8
