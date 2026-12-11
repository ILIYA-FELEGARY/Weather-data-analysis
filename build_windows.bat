@echo off
setlocal
cd /d "%~dp0"
if not exist .venv (
  py -3 -m venv .venv
  if errorlevel 1 goto error
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements-build.txt
if errorlevel 1 goto error
pyinstaller --noconfirm --clean WeatherAnalysis.spec
if errorlevel 1 goto error
echo.
echo Build complete: dist\WeatherAnalysis\WeatherAnalysis.exe
echo Next: compile installer\WeatherAnalysis.iss with Inno Setup.
pause
exit /b 0
:error
echo Build failed. Review the error above.
pause
exit /b 1
