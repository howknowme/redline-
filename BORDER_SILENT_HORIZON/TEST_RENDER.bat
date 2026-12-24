@echo off
rem Ten Full HD test frames, one per check point, into Previews\Test. Measures the real time per frame.
cd /d "%~dp0"
call "Scripts\find_blender.bat"
if errorlevel 1 (
  pause
  exit /b 1
)
"%BPY%" "Scripts\render_manager.py" render --blender "%BLENDER%" --first 30 --last 705 --step 75 --frames-dir "Previews\Test" --no-video
pause
