@echo off
chcp 65001 >nul
cd /d "%~dp0"
call .venv\Scripts\activate
pip install -r requirements.txt pyinstaller
pyinstaller --noconfirm --clean --windowed --name OCR-Romania-Pro --icon=assets/ocr-romania-pro.ico --add-data "assets/ocr-romania-pro.ico;assets" --collect-all PySide6 --collect-all pymupdf --collect-all rapidocr --collect-all onnxruntime main.py
pause
