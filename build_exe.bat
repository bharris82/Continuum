@echo off
echo Setting up build environment...

if not exist venv (
    echo Creating virtual environment...
    python -m venv venv
)

call venv\Scripts\activate.bat

echo Installing dependencies (including PyInstaller)...
pip install -r requirements.txt

echo Cleaning up previous builds...
rmdir /s /q build
rmdir /s /q dist
del /q *.spec

echo Converting logo to .ico...
python -c "from PIL import Image; img = Image.open('logo.png'); img.save('logo.ico', format='ICO', sizes=[(256, 256)])"

echo Building executable...
echo This may take a few minutes.
pyinstaller --noconsole --onefile --name Continuum --collect-all customtkinter --icon=logo.ico app.py

echo.
echo ========================================================
echo Build Complete!
echo ========================================================
echo Your standalone application is located in the "dist" folder:
echo dist\Continuum.exe
echo.
echo You can zip this file and share it with others.
echo ========================================================
pause
