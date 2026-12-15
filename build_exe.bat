@echo off
chcp 65001 >nul
cd /d "%~dp0"
call .venv\Scripts\activate
pip install -r requirements.txt pyinstaller

set "MODEL_DATA="
if exist "vendor\rapidocr_models\PP-OCRv6_det_tiny.onnx" (
  set "MODEL_DATA=--add-data vendor/rapidocr_models;rapidocr_models"
) else (
  echo ATENTIE: modelele ONNX locale lipsesc; RapidOCR poate necesita internet la prima pornire.
)

if exist "vendor\Tesseract-OCR\tesseract.exe" (
  pyinstaller --noconfirm --clean --windowed --name OCR-Romania-Pro --icon=assets/ocr-romania-pro.ico --add-data "assets/ocr-romania-pro.ico;assets" --add-data "vendor/Tesseract-OCR;tesseract" %MODEL_DATA% --collect-all PySide6 --collect-all pymupdf --collect-all rapidocr --collect-all onnxruntime main.py
) else (
  echo ATENTIE: vendor\Tesseract-OCR nu exista. EXE va include doar RapidOCR.
  pyinstaller --noconfirm --clean --windowed --name OCR-Romania-Pro --icon=assets/ocr-romania-pro.ico --add-data "assets/ocr-romania-pro.ico;assets" %MODEL_DATA% --collect-all PySide6 --collect-all pymupdf --collect-all rapidocr --collect-all onnxruntime main.py
)
pause
