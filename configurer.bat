@echo off
rem Change l'entree son ou le jeton Hugging Face (fichier .env).
cd /d "%~dp0"
if exist .venv\Scripts\python.exe (
    .venv\Scripts\python.exe outils\configurer.py
) else (
    py -3.11 outils\configurer.py
)
pause
