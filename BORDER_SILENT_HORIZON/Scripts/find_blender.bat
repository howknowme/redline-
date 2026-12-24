@echo off
rem Sets BLENDER (blender.exe) and BPY (python.exe shipped with it). To force a path, put it into blender_path.txt in the project folder.
set "BLENDER="
set "BPY="
if exist "%~dp0..\blender_path.txt" set /p BLENDER=<"%~dp0..\blender_path.txt"
if defined BLENDER if exist "%BLENDER%" goto found
set "BLENDER="
for /d %%D in ("%ProgramFiles%\Blender Foundation\Blender *") do if exist "%%D\blender.exe" set "BLENDER=%%D\blender.exe"
if defined BLENDER goto found
if exist "%ProgramFiles(x86)%\Steam\steamapps\common\Blender\blender.exe" set "BLENDER=%ProgramFiles(x86)%\Steam\steamapps\common\Blender\blender.exe"
if defined BLENDER goto found
for /f "delims=" %%P in ('where blender.exe 2^>nul') do if not defined BLENDER set "BLENDER=%%P"
if defined BLENDER goto found
echo Blender not found. Write the full path to blender.exe into blender_path.txt in the project folder.
exit /b 1
:found
for %%F in ("%BLENDER%") do set "BDIR=%%~dpF"
for /d %%D in ("%BDIR%*") do if exist "%%D\python\bin\python.exe" set "BPY=%%D\python\bin\python.exe"
if not defined BPY for /f "delims=" %%P in ('where python.exe 2^>nul') do if not defined BPY set "BPY=%%P"
if not defined BPY (
  echo Python not found next to Blender.
  exit /b 1
)
echo Blender: %BLENDER%
exit /b 0
