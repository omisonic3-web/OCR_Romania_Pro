@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (echo Rulati install.bat mai intai & pause & exit /b 1)
call .venv\Scripts\activate
python main.py
