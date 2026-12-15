@echo off
chcp 65001 >nul
cd /d "%~dp0"
call .venv\Scripts\activate
pip install -r requirements.txt pyinstaller

REM Include Tesseract daca directorul vendor exista (exe + DLL-uri + tessdata\ron.traineddata).
if exist "vendor\Tesseract-OCR\tesseract.exe" (
  pyinstaller --noconfirm --clean --windowed --name OCR-Romania-Pro --icon=assets/ocr-romania-pro.ico --add-data "assets/ocr-romania-pro.ico;assets" --add-data "vendor/Tesseract-OCR;tesseract" --add-data "vendor/rapidocr_models;rapidocr_models" --collect-all PySide6 --collect-all pymupdf --collect-all rapidocr --collect-all onnxruntime main.py
) else (
  echo ATENTIE: vendor\Tesseract-OCR nu exista. EXE va include doar RapidOCR.
  pyinstaller --noconfirm --clean --windowed --name OCR-Romania-Pro --icon=assets/ocr-romania-pro.ico --add-data "assets/ocr-romania-pro.ico;assets" --add-data "vendor/rapidocr_models;rapidocr_models" --collect-all PySide6 --collect-all pymupdf --collect-all rapidocr --collect-all onnxruntime main.py
)
pause
