@echo off
rem Builds and verifies the MP4 from the ready frames.
cd /d "%~dp0"
call "Scripts\find_blender.bat"
if errorlevel 1 (
  pause
  exit /b 1
)
"%BPY%" "Scripts\render_manager.py" video --blender "%BLENDER%"
pause
