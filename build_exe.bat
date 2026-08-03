@echo off
setlocal
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python -m pip install pyinstaller
python -m PyInstaller --noconfirm --clean --windowed --name "ABS Translation Document Suite" --collect-all google.genai --collect-all argostranslate main.py
echo.
echo Build complete. Open the dist folder to find the application.
pause
