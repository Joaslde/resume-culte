@echo off
rem Mise a jour apres un git push depuis l'ordinateur de developpement.
rem Garde les cultes deja enregistres (dossier donnees, jamais touche par git).
setlocal
cd /d "%~dp0"
set PY=.venv\Scripts\python.exe

%PY% outils\verifier_avant_maj.py || goto :erreur

echo === Recuperation du code ===
git pull --ff-only || goto :erreur

echo === Bibliotheques ===
%PY% -m pip install -r requirements.txt -c contraintes.txt || goto :erreur

echo === Interface ===
if not exist interface\vendor\vue.esm-browser.prod.js (
    if not exist interface\vendor mkdir interface\vendor
    curl -L -f -o interface\vendor\vue.esm-browser.prod.js https://unpkg.com/vue@3.5/dist/vue.esm-browser.prod.js || goto :erreur
)

echo === Redemarrage du service ===
%PY% outils\arreter_service.py
timeout /t 3 /nobreak >nul
start "" .venv\Scripts\pythonw.exe -m service.api

echo Mise a jour terminee.
pause
exit /b 0

:erreur
echo ERREUR : mise a jour interrompue.
pause
exit /b 1
