@echo off
rem Lance le service dans une console visible, pour voir les erreurs (depannage).
cd /d "%~dp0"
.venv\Scripts\python.exe -m service.api
pause
