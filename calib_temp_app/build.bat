@echo off
rem Build CalibTemp.exe locally on Windows. Output: calib_temp_app\dist\CalibTemp.exe
rem Optional: build.bat C:\CalibTemp   (also copies the EXE there)
setlocal
cd /d "%~dp0"

python --version || (echo Python 3.8+ is required. & exit /b 1)
python -m unittest discover -s tests || (echo Tests failed. & exit /b 1)
python -m pip install --quiet pyinstaller==6.10.0 || exit /b 1
python -m PyInstaller run.py --onefile --windowed --name CalibTemp --noconfirm --exclude-module PIL --add-data "config.example.json;." || exit /b 1

echo.
echo Built: %CD%\dist\CalibTemp.exe
if not "%~1"=="" (
  if not exist "%~1" mkdir "%~1"
  copy /y dist\CalibTemp.exe "%~1\CalibTemp.exe" >nul && echo Copied to %~1\CalibTemp.exe
)
endlocal
